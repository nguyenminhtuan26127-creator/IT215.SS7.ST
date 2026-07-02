from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from datetime import datetime
import logging

app = FastAPI()

logging.basicConfig(level=logging.ERROR)
logger = logging.getLogger("order_api")

# Dữ liệu
orders_db = [
    {"id": 1, "code": "SP001", "status": "PENDING"},
    {"id": 2, "code": "SP002", "status": "DELIVERED"},
]

# HÀM TIỆN ÍCH: build Unified Envelope response
def build_envelope(status_code: int, message: str, data=None, error=None, path: str = ""):
    return {
        "statusCode": status_code,
        "message": message,
        "data": data,
        "error": error,
        "timestamp": datetime.utcnow().isoformat(),
        "path": path,
    }



# GLOBAL EXCEPTION HANDLERS 

# Lỗi Validation
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content=build_envelope(
            status_code=422,
            message="Dữ liệu gửi lên không hợp lệ",
            data=None,
            error=exc.errors(),
            path=str(request.url.path),
        ),
    )


# Lỗi HTTP chủ động 
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content=build_envelope(
            status_code=exc.status_code,
            message=exc.detail,
            data=None,
            error="HTTP_EXCEPTION",
            path=str(request.url.path),
        ),
    )


# Lỗi hệ thống runtime không lường trước (Crash Error - OWASP A05)
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    # Ghi log chi tiết lỗi thật (chỉ ở server), tuyệt đối không trả ra ngoài
    logger.error(f"Unhandled exception tại {request.url.path}: {str(exc)}", exc_info=True)

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content=build_envelope(
            status_code=500,
            message="Đã có lỗi xảy ra, vui lòng thử lại sau",
            data=None,
            error="INTERNAL_SERVER_ERROR",
            path=str(request.url.path),
        ),
    )


# DELETE — Hủy đơn hàng

@app.delete("/orders/{order_id}")
def cancel_order(order_id: int, request: Request):
    # Tìm đơn hàng theo id
    order = next((o for o in orders_db if o["id"] == order_id), None)

    # --- Trường hợp: order_id không tồn tại ---
    if order is None:
        raise HTTPException(
            status_code=404,
            detail=f"Không tìm thấy đơn hàng với id = {order_id}"
        )

    # Trường hợp: đơn hàng đã DELIVERED, không cho phép hủy 
    if order["status"] == "DELIVERED":
        raise HTTPException(
            status_code=400,
            detail=f"Đơn hàng {order['code']} đã giao thành công, không thể hủy"
        )

    # Trường hợp hợp lệ: cập nhật trạng thái, KHÔNG xóa cứng 
    order["status"] = "CANCELLED"

    return build_envelope(
        status_code=200,
        message=f"Hủy đơn hàng {order['code']} thành công",
        data=order,
        error=None,
        path=str(request.url.path),
    )