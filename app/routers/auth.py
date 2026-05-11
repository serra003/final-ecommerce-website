from fastapi import APIRouter, HTTPException, status, Depends
from app.database import get_db
from app.schemas import UserRegister, UserLogin, Token, UserOut
from app.auth import hash_password, verify_password, create_access_token, get_current_user

router = APIRouter()


# =====================
# REGISTER
# =====================
@router.post("/register", response_model=UserOut, status_code=201)
def register(body: UserRegister):
    with get_db() as db:
        existing = db.execute(
            "SELECT id FROM users WHERE email = ?",
            (body.email,)
        ).fetchone()

        if existing:
            raise HTTPException(status_code=400, detail="Email already in use")

        db.execute(
            "INSERT INTO users (email, password) VALUES (?, ?)",
            (body.email, hash_password(body.password)),
        )

        user = db.execute(
            "SELECT id, email FROM users WHERE email = ?",
            (body.email,)
        ).fetchone()

    return dict(user)


# =====================
# LOGIN
# =====================
@router.post("/login", response_model=Token)
def login(body: UserLogin):
    with get_db() as db:
        user = db.execute(
            "SELECT * FROM users WHERE email = ?",
            (body.email,)
        ).fetchone()

    if not user or not verify_password(body.password, user["password"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials"
        )

    token = create_access_token({
        "id": user["id"],
        "email": user["email"]
    })

    return {"access_token": token}


# =====================
# ME (FIXED)
# =====================
@router.get("/me", response_model=UserOut)
def me(current_user: dict = Depends(get_current_user)):
    return current_user