"""Authenticated local store workspace. The public demo has no account routes."""
import hashlib
from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from backend.app.security import auth

router = APIRouter(tags=["Private workspace"])


class LoginBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(min_length=1, max_length=254)
    password: str = Field(min_length=1, max_length=128)


class ReportBody(BaseModel):
    model_config = ConfigDict(extra="forbid")
    snapshot_id: str = Field(min_length=1, max_length=80)


def principal(request):
    return request.state.principal


def unavailable():
    return HTTPException(503, "خدمة الحسابات الخاصة غير متاحة حاليًا.")


@router.post("/auth/login")
def sign_in(body: LoginBody, request: Request, response: Response):
    # Separate per-identity throttle complements the per-client/global middleware.
    key = hashlib.sha256(body.email.strip().casefold().encode()).hexdigest()
    allowed, retry = request.app.state.rate_limiter.allow(("login-account",key), 5)
    if not allowed:
        raise HTTPException(429, "محاولات كثيرة. حاولي مرة أخرى لاحقًا.", headers={"Retry-After":str(retry)})
    try:
        token, expires, user = auth.login(body.email, body.password)
    except auth.InvalidCredentials:
        raise HTTPException(401, "البريد الإلكتروني أو كلمة المرور غير صحيحة.") from None
    except Exception:
        raise unavailable() from None
    response.headers["Cache-Control"] = "no-store"
    return {"access_token":token,"token_type":"bearer","expires_at":expires,"user":user.public()}


@router.get("/auth/me")
def current_user(request: Request):
    return principal(request).public()


@router.post("/auth/logout")
def sign_out(request: Request):
    try:
        auth.logout(request.state.token,principal(request))
    except Exception:
        raise unavailable() from None
    return {"status":"logged_out"}


def service(request, operation, *args):
    try:
        return getattr(auth.PrivateRepository(principal(request)),operation)(*args)
    except PermissionError:
        raise HTTPException(403, "ليس لديك صلاحية لهذه العملية.") from None
    except Exception:
        raise unavailable() from None


@router.get("/private/store")
def store(request: Request):
    return service(request,"store")


@router.get("/private/reports")
def reports(request: Request):
    return {"reports":service(request,"reports")}


@router.get("/private/reports/{report_id}")
def report(request: Request, report_id: str):
    result = service(request,"reports",report_id[:80]) if len(report_id)<=80 else None
    if result is None:
        raise HTTPException(404,"التقرير غير موجود.")
    return result


@router.get("/private/snapshots")
def snapshots(request: Request):
    return {"snapshots":service(request,"snapshots")}


@router.post("/private/reports",status_code=201)
def create_report(request: Request, body: ReportBody):
    result = service(request,"generate_report",body.snapshot_id)
    if result is None:
        raise HTTPException(404,"البيانات غير موجودة.")
    return result


@router.get("/private/conversations/{conversation_id}")
def conversation(request: Request,conversation_id: str):
    rows = service(request,"conversation",conversation_id) if len(conversation_id)<=80 else []
    if not rows:
        raise HTTPException(404,"المحادثة غير موجودة.")
    return {"turns":rows}


@router.get("/private/audit")
def audit(request: Request):
    return {"events":service(request,"audit_events")}
