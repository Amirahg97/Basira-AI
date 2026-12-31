"""Enforce auth before multipart parsing; bounded rate limits and secure responses."""
from fastapi.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

from backend.app.config import local_workbooks_only, public_demo_only
from backend.app.security import auth


def response(status, detail, headers=None):
    return JSONResponse(status_code=status,content={"detail":detail},headers=headers or {})


def _headers(result, sensitive):
    result.headers["X-Content-Type-Options"]="nosniff"
    result.headers["X-Frame-Options"]="DENY"
    result.headers["Referrer-Policy"]="no-referrer"
    if sensitive:
        result.headers["Cache-Control"]="no-store"
    return result


async def enforce(request, call_next):
    path = request.scope["path"].rstrip("/")
    upload = path == "/upload" or path.startswith("/upload/")
    account = path == "/auth" or path.startswith("/auth/")
    private = path == "/private" or path.startswith("/private/")
    demo = path == "/demo" or path.startswith("/demo/")
    ops = path == "/ops/metrics"
    sensitive = account or private or upload or ops
    if request.method == "OPTIONS":
        return _headers(await call_next(request), sensitive)
    if public_demo_only() and (account or private or upload):
        return _headers(response(403,"هذه الوظيفة غير متاحة في النسخة التجريبية العامة."),True)

    # Early rejection of oversized JSON; require a length for account/private
    # POST requests so chunked JSON cannot bypass the bound.
    if request.method == "POST" and (account or private):
        try:
            length = int(request.headers.get("content-length","-1"))
        except ValueError:
            length = -1
        if not 0 <= length <= 16384 or request.headers.get("transfer-encoding"):
            return _headers(response(413,"حجم الطلب غير مسموح."),True)

    legacy = (upload and local_workbooks_only() and request.client is not None
              and request.client.host in ("127.0.0.1","::1"))
    if not legacy and (sensitive or demo):
        limiter = request.app.state.rate_limiter
        # Do not trust arbitrary X-Forwarded-For supplied by clients.
        ip = request.client.host if request.client else "unknown"
        kind, per_client, total = ("login",10,120) if path == "/auth/login" else (
            ("ops",20,120) if ops else ("upload",20,200) if upload else ("private",120,1200) if sensitive else ("demo",240,2000))
        for key, budget in ((("global",kind),total), (("client",kind,ip),per_client)):
            allowed,retry = limiter.allow(key,budget)
            if not allowed:
                return _headers(response(429,"عدد الطلبات تجاوز الحد المسموح.",{"Retry-After":str(retry)}),sensitive)

    if (private or upload or account and path != "/auth/login") and not legacy:
        header = request.headers.get("authorization","")
        if not header.startswith("Bearer "):
            return _headers(response(401,"سجلي الدخول أولًا.",{"WWW-Authenticate":"Bearer"}),True)
        token = header[7:]
        try:
            principal = await run_in_threadpool(auth.authenticate,token)
        except auth.InvalidCredentials:
            return _headers(response(401,"الجلسة غير صالحة أو منتهية.",{"WWW-Authenticate":"Bearer"}),True)
        except Exception:
            return _headers(response(503,"خدمة الحسابات الخاصة غير متاحة حاليًا."),True)
        request.state.principal=principal
        request.state.token=token
        if upload and not principal.can_write:
            try:
                await run_in_threadpool(auth.record,principal,"authorization_denied","denied")
            except Exception:
                return _headers(response(503,"تعذر التحقق من الصلاحيات."),True)
            return _headers(response(403,"ليس لديك صلاحية رفع الملفات."),True)

    result = await call_next(request)
    if upload and not legacy:
        try:
            await run_in_threadpool(auth.record,request.state.principal,"upload",
                                    "success" if result.status_code < 400 else "failure")
        except Exception:
            return _headers(response(503,"تعذر تسجيل العملية."),True)
    return _headers(result,sensitive)
