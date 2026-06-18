from sqlalchemy import event, select
from sqlalchemy.orm import Session

from .leasing import Listing, Contract
from .user import User


USER_ROLE_PREFIXES = {
    'landlord': '2026531',
    'tenant': '2028406',
    'admin': '2020000',
}
CONTRACT_PREFIX = '2029'

DEFAULT_USER_PREFIX = '2020000'


def _role_prefix(role: str | None) -> str:
    return USER_ROLE_PREFIXES.get(role or '', DEFAULT_USER_PREFIX)


def _max_suffix_for_prefix(existing_codes: list[str], prefix: str) -> int:
    max_seq = 0
    for code in existing_codes:
        if not code or not code.startswith(prefix):
            continue
        suffix = code[len(prefix):]
        if suffix.isdigit():
            max_seq = max(max_seq, int(suffix))
    return max_seq


def _max_listing_suffix(existing_codes: list[str], landlord_public_id: str) -> int:
    max_seq = 0
    prefix = f'{landlord_public_id}-'
    for code in existing_codes:
        if not code or not code.startswith(prefix):
            continue
        suffix = code.split('-', 1)[1]
        if suffix.isdigit():
            max_seq = max(max_seq, int(suffix))
    return max_seq


@event.listens_for(Session, 'before_flush')
def assign_public_ids(session, flush_context, instances):
    new_users = [obj for obj in session.new if isinstance(obj, User) and not obj.public_id]
    if new_users:
        existing_codes = session.execute(
            select(User.public_id).where(User.public_id.is_not(None))
        ).scalars().all()
        next_by_prefix = {
            prefix: _max_suffix_for_prefix(existing_codes, prefix)
            for prefix in USER_ROLE_PREFIXES.values()
        }

        for user in new_users:
            prefix = _role_prefix(user.role)
            next_by_prefix[prefix] = next_by_prefix.get(prefix, 0) + 1
            user.public_id = f'{prefix}{next_by_prefix[prefix]:03d}'

    new_listings = [obj for obj in session.new if isinstance(obj, Listing) and not obj.public_id]
    if new_listings:
        existing_codes = session.execute(
            select(Listing.public_id).where(Listing.public_id.is_not(None))
        ).scalars().all()
        next_by_landlord = {}

        for listing in new_listings:
            landlord_public_id = None
            if getattr(listing, 'landlord', None) is not None:
                landlord_public_id = getattr(listing.landlord, 'public_id', None)

            if not landlord_public_id and listing.landlord_id:
                landlord_public_id = session.execute(
                    select(User.public_id).where(User.id == listing.landlord_id)
                ).scalar_one_or_none()

            if not landlord_public_id:
                raise ValueError('无法生成房源ID：缺少房东ID或房东长ID')

            if landlord_public_id not in next_by_landlord:
                next_by_landlord[landlord_public_id] = _max_listing_suffix(existing_codes, landlord_public_id)

            next_by_landlord[landlord_public_id] += 1
            listing.public_id = f'{landlord_public_id}-{next_by_landlord[landlord_public_id]}'

    new_contracts = [obj for obj in session.new if isinstance(obj, Contract) and not obj.public_id]
    if new_contracts:
        existing_codes = session.execute(
            select(Contract.public_id).where(Contract.public_id.is_not(None))
        ).scalars().all()
        next_seq = _max_suffix_for_prefix(existing_codes, CONTRACT_PREFIX) + 1

        for contract in new_contracts:
            contract.public_id = f'{CONTRACT_PREFIX}{next_seq:06d}'
            next_seq += 1