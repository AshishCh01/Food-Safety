import sys
import os
import json
import uuid
from datetime import timedelta

sys.path.insert(0, os.path.abspath('Backend'))
from dotenv import load_dotenv
load_dotenv('Backend/.env')

from app.core.security import _create_token, TokenType

def refresh_test_user_tokens():
    with open("eval/test_users.json", "r") as f:
        data = json.load(f)

    # 7 days expiry for evaluation scripts
    exp_delta = timedelta(days=7)

    for role_key, user in data["users"].items():
        user_id = uuid.UUID(user["id"])
        dist_id = user.get("district_id")
        
        token = _create_token(
            subject=user_id,
            token_type=TokenType.ACCESS,
            expires_delta=exp_delta,
            extra_claims={
                "role": user["role"],
                "district_id": dist_id,
                "status": "active",
                "sid": None,
            }
        )
        user["token"] = token

    with open("eval/test_users.json", "w") as f:
        json.dump(data, f, indent=2)

    print("Refreshed test user tokens with 7-day expiry in eval/test_users.json")

def get_headers(role_key: str) -> dict:
    with open("eval/test_users.json", "r") as f:
        data = json.load(f)
    token = data["users"][role_key]["token"]
    return {"Authorization": f"Bearer {token}"}

if __name__ == "__main__":
    refresh_test_user_tokens()
