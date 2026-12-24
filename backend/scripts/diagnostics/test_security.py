from app.core.security import (
    hash_password,
    verify_password,
    create_access_token,
    decode_access_token
)


password = "TestPassword123"

hashed_password = hash_password(password)

print("Password hashed:", hashed_password != password)

print(
    "Password verification:",
    verify_password(password, hashed_password)
)

token = create_access_token("test-user-123")

print("JWT created:", bool(token))

decoded_token = decode_access_token(token)

print("JWT user ID:", decoded_token["sub"])
