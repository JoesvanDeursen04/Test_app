"""
GET /shop/items, GET /shop/my-items, POST /shop/purchase/{item_id}, POST /shop/equip/{item_id}

Cosmetic-only shop: avatars, themes, badges -- no gameplay effect. IM is
earned through play (services/gamification.py); there's no real-money
purchase path here. Spending only ever touches im_spent, never
overall_points or anything that affects competition standing.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_manager
from app.models import CosmeticItem, Manager, ManagerCosmetic
from app.schemas import CosmeticItemOut, ManagerCosmeticOut

router = APIRouter(prefix="/shop", tags=["shop"])


@router.get("/items", response_model=list[CosmeticItemOut])
def list_shop_items(db: Session = Depends(get_db)) -> list[CosmeticItem]:
    return db.execute(select(CosmeticItem).where(CosmeticItem.is_active.is_(True))).scalars().all()


@router.get("/my-items", response_model=list[ManagerCosmeticOut])
def my_items(
    manager: Manager = Depends(get_current_manager), db: Session = Depends(get_db)
) -> list[ManagerCosmetic]:
    return db.execute(select(ManagerCosmetic).where(ManagerCosmetic.manager_id == manager.id)).scalars().all()


@router.post("/purchase/{item_id}", response_model=ManagerCosmeticOut, status_code=status.HTTP_201_CREATED)
def purchase_item(
    item_id: int, manager: Manager = Depends(get_current_manager), db: Session = Depends(get_db)
) -> ManagerCosmetic:
    item = db.get(CosmeticItem, item_id)
    if item is None or not item.is_active:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Item not found")

    already_owned = db.execute(
        select(ManagerCosmetic.id).where(
            ManagerCosmetic.manager_id == manager.id, ManagerCosmetic.cosmetic_item_id == item_id
        )
    ).first()
    if already_owned is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, "You already own this item")

    if manager.im_balance < item.price_im:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"Not enough IM: this costs {item.price_im}, you have {manager.im_balance}",
        )

    manager.im_spent += item.price_im
    owned = ManagerCosmetic(manager_id=manager.id, cosmetic_item_id=item_id)
    db.add(owned)
    db.add(manager)
    db.commit()
    db.refresh(owned)
    return owned


@router.post("/equip/{item_id}", response_model=ManagerCosmeticOut)
def equip_item(
    item_id: int, manager: Manager = Depends(get_current_manager), db: Session = Depends(get_db)
) -> ManagerCosmetic:
    owned = db.execute(
        select(ManagerCosmetic).where(
            ManagerCosmetic.manager_id == manager.id, ManagerCosmetic.cosmetic_item_id == item_id
        )
    ).scalar_one_or_none()
    if owned is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "You don't own this item")

    # Unequip anything else of the same category first -- one equipped item
    # per category (avatar / theme / badge). Not a DB constraint since it
    # needs a join to CosmeticItem to know the category.
    same_category = db.execute(
        select(ManagerCosmetic)
        .join(CosmeticItem, CosmeticItem.id == ManagerCosmetic.cosmetic_item_id)
        .where(
            ManagerCosmetic.manager_id == manager.id,
            CosmeticItem.category == owned.cosmetic_item.category,
            ManagerCosmetic.is_equipped.is_(True),
        )
    ).scalars().all()
    for other in same_category:
        other.is_equipped = False
        db.add(other)

    owned.is_equipped = True
    db.add(owned)
    db.commit()
    db.refresh(owned)
    return owned
