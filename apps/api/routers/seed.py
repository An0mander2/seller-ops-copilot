from fastapi import APIRouter

from models.schemas import SeedDataResponse
from services.seed_loader import load_seed_data

router = APIRouter()


@router.get("/seed-data", response_model=SeedDataResponse)
def get_seed_data():
    """Return orders, refunds, inventory from data/seed."""
    data = load_seed_data()
    return SeedDataResponse(
        orders=data["orders"],
        refunds=data["refunds"],
        inventory=data["inventory"],
    )
