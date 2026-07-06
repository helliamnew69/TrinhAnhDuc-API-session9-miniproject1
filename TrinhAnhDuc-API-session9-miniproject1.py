from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, Request, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

app = FastAPI(title="Flight Manager API")

# In-memory database
flights_db = [
    {
        "id": 1,
        "flight_number": "VN-213",
        "destination": "Da Nang",
        "available_seats": 45,
        "status": "scheduled",
        "created_at": "2026-07-01T08:00:00"
    },
    {
        "id": 2,
        "flight_number": "VJ-122",
        "destination": "Phu Quoc",
        "available_seats": 12,
        "status": "scheduled",
        "created_at": "2026-07-01T09:00:00"
    }
]


# Request model
class FlightCreate(BaseModel):
    flight_number: str = Field(..., min_length=5, max_length=10)
    destination: str = Field(..., min_length=1)
    available_seats: int = Field(..., ge=1)


# Global exception handler
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    error_message = None

    if exc.status_code == status.HTTP_400_BAD_REQUEST:
        error_message = "ERR-AIR-01: Flight number conflict in current active schedule database."
    elif exc.status_code == status.HTTP_404_NOT_FOUND:
        error_message = "ERR-AIR-02: Target flight ID is missing from system scope."

    return JSONResponse(
        status_code=exc.status_code,
        content={
            "statusCode": exc.status_code,
            "message": exc.detail,
            "data": None,
            "error": error_message,
            "path": request.url.path
        }
    )


# Get all flights
@app.get("/flights")
def get_flights(
    request: Request,
    status_filter: Optional[str] = Query(None, alias="status")
):
    result = flights_db

    if status_filter:
        result = [
            flight
            for flight in flights_db
            if flight["status"].lower() == status_filter.lower()
        ]

    return {
        "statusCode": status.HTTP_200_OK,
        "message": "Lấy danh sách chuyến bay thành công!",
        "data": result,
        "error": None,
        "path": request.url.path
    }


# Create new flight
@app.post("/flights", status_code=status.HTTP_201_CREATED)
def create_flight(request: Request, flight: FlightCreate):
    for item in flights_db:
        if item["flight_number"].lower() == flight.flight_number.lower():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Lỗi: Số hiệu chuyến bay này đã tồn tại trên hệ thống điều hành!"
            )

    new_flight = {
        "id": max([f["id"] for f in flights_db], default=0) + 1,
        "flight_number": flight.flight_number,
        "destination": flight.destination,
        "available_seats": flight.available_seats,
        "status": "scheduled",
        "created_at": datetime.now().isoformat()
    }

    flights_db.append(new_flight)

    return {
        "statusCode": status.HTTP_201_CREATED,
        "message": "Khởi tạo chuyến bay mới thành công!",
        "data": new_flight,
        "error": None,
        "path": request.url.path
    }


# Delete flight
@app.delete("/flights/{flight_id}")
def delete_flight(request: Request, flight_id: int):
    for flight in flights_db:
        if flight["id"] == flight_id:
            flights_db.remove(flight)

            return {
                "statusCode": status.HTTP_200_OK,
                "message": "Hủy chuyến bay thành công!",
                "data": None,
                "error": None,
                "path": request.url.path
            }

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Lỗi: Không tìm thấy mã chuyến bay yêu cầu để hủy!"
    )