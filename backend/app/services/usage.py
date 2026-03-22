from sqlalchemy.orm import Session
from sqlalchemy import text
from datetime import datetime, timezone

COST_RATES = {
    "gpt_input_per_1k":     0.000150,
    "gpt_output_per_1k":    0.000600,
    "gemini_per_image":     0.000100,   # base per image call
    "gemini_tokens_per_1k": 0.000075,   # gemini-1.5-flash input tokens
    "sarvam_per_minute":    0.000360,
}
USD_TO_INR = 83.5


def calc_cost(service: str, **kwargs) -> tuple[float, float]:
    usd = 0.0
    if service == "gpt":
        usd = (kwargs.get("input_tokens", 0) / 1000 * COST_RATES["gpt_input_per_1k"] +
               kwargs.get("output_tokens", 0) / 1000 * COST_RATES["gpt_output_per_1k"])
    elif service == "gemini":
        usd = (kwargs.get("images_count", 0) * COST_RATES["gemini_per_image"] +
               kwargs.get("input_tokens", 0)  / 1000 * COST_RATES["gemini_tokens_per_1k"] +
               kwargs.get("output_tokens", 0) / 1000 * 0.000300)  # gemini flash output rate
    elif service == "sarvam":
        usd = (kwargs.get("stt_seconds", 0) / 60) * COST_RATES["sarvam_per_minute"]
    return round(usd, 6), round(usd * USD_TO_INR, 4)


def log_usage(db: Session, user_id: str, service: str, action: str,
              subscription_id: str = None, family_group_id: str = None, **kwargs):
    cost_usd, cost_inr = calc_cost(service, **kwargs)
    db.execute(text("""
        INSERT INTO usage_logs
          (user_id, subscription_id, family_group_id, service, action,
           input_tokens, output_tokens, images_count, stt_seconds,
           characters, cost_usd, cost_inr)
        VALUES
          (:user_id, :subscription_id, :family_group_id, :service, :action,
           :input_tokens, :output_tokens, :images_count, :stt_seconds,
           :characters, :cost_usd, :cost_inr)
    """), {
        "user_id": user_id,
        "subscription_id": subscription_id,
        "family_group_id": family_group_id,
        "service": service,
        "action": action,
        "input_tokens": kwargs.get("input_tokens", 0),
        "output_tokens": kwargs.get("output_tokens", 0),
        "images_count": kwargs.get("images_count", 0),
        "stt_seconds": kwargs.get("stt_seconds", 0),
        "characters": kwargs.get("characters", 0),
        "cost_usd": cost_usd,
        "cost_inr": cost_inr,
    })
    db.commit()


def get_monthly_usage(db: Session, user_id: str, family_group_id: str = None) -> dict:
    now = datetime.now(timezone.utc)
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    if family_group_id:
        rows = db.execute(text("""
            SELECT service, images_count, stt_seconds,
                   input_tokens, output_tokens, cost_inr
            FROM usage_logs
            WHERE family_group_id = :gid
              AND created_at >= :start
        """), {"gid": family_group_id, "start": month_start}).fetchall()
    else:
        rows = db.execute(text("""
            SELECT service, images_count, stt_seconds,
                   input_tokens, output_tokens, cost_inr
            FROM usage_logs
            WHERE user_id = :uid
              AND created_at >= :start
        """), {"uid": user_id, "start": month_start}).fetchall()

    totals = {"images_uploaded": 0, "stt_minutes": 0.0,
              "gpt_tokens": 0, "total_cost_inr": 0.0}

    for row in rows:
        totals["images_uploaded"] += row.images_count or 0
        totals["stt_minutes"]     += (row.stt_seconds or 0) / 60
        totals["gpt_tokens"]      += (row.input_tokens or 0) + (row.output_tokens or 0)
        totals["total_cost_inr"]  += float(row.cost_inr or 0)

    totals["stt_minutes"]    = round(totals["stt_minutes"], 1)
    totals["total_cost_inr"] = round(totals["total_cost_inr"], 2)
    return totals
