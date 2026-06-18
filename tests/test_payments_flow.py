from datetime import date

from werkzeug.security import generate_password_hash

from app.extensions import db
from app.models import Contract, Listing, Payment, User

TEST_SECRET = ''.join(['rent', '-flow', '-safe', '-2026'])


def _create_user(username, role, public_id, phone, id_card):
    user = User()
    user.public_id = public_id
    user.username = username
    user.password_hash = generate_password_hash(TEST_SECRET)
    user.role = role
    user.real_name = username
    user.phone = phone
    user.email = f'{username}@example.com'
    user.gender = '男'
    user.id_card = id_card
    return user


def _seed_contract_fixture(app):
    with app.app_context():
        landlord = _create_user('landlord_pay', 'landlord', '2026531001', '13800000001', '110101199001010001')
        tenant = _create_user('tenant_pay', 'tenant', '2028406001', '13800000002', '110101199001010002')
        db.session.add_all([landlord, tenant])
        db.session.flush()

        listing = Listing()
        listing.public_id = '2026531001-99'
        listing.landlord_id = landlord.id
        listing.title = 'Payment Test Listing'
        listing.description = 'Listing for payment tests'
        listing.rent = 2000
        listing.address = 'Test Road 100'
        listing.area_name = 'Test District'
        listing.property_type = '2室1厅'
        listing.status = 'available'
        db.session.add(listing)
        db.session.flush()

        contract = Contract()
        contract.public_id = '2029000001'
        contract.tenant_id = tenant.id
        contract.landlord_id = landlord.id
        contract.listing_id = listing.id
        contract.start_date = date(2026, 1, 1)
        contract.end_date = date(2026, 3, 1)
        contract.rent_amount = 2000
        contract.deposit_amount = 2000
        contract.status = 'active'
        db.session.add(contract)
        db.session.commit()

        return landlord.username, tenant.username, contract.id


def _login(client, username, secret=TEST_SECRET):
    resp = client.post('/api/auth/login', json={'username': username, 'password': secret})
    assert resp.status_code == 200


def _logout(client):
    resp = client.post('/api/auth/logout')
    assert resp.status_code == 200


def test_payments_auto_generate_and_tenant_pay_flow(app, client):
    _, tenant_username, contract_id = _seed_contract_fixture(app)

    _login(client, tenant_username)

    contracts_resp = client.get('/api/payments/contracts')
    assert contracts_resp.status_code == 200
    contracts_payload = contracts_resp.get_json()
    assert contracts_payload['total'] == 1
    assert contracts_payload['contracts'][0]['id'] == contract_id

    payments_resp = client.get(f'/api/payments/contract/{contract_id}')
    assert payments_resp.status_code == 200
    payments_payload = payments_resp.get_json()
    assert payments_payload['created_count'] == 2
    assert payments_payload['total'] == 2
    assert len(payments_payload['payments']) == 2
    assert payments_payload['contract']['unpaid_count'] == 2

    first_payment_id = payments_payload['payments'][0]['id']
    pay_resp = client.put(f'/api/payments/{first_payment_id}/pay')
    assert pay_resp.status_code == 200
    assert pay_resp.get_json()['payment']['status'] == 'paid'

    with app.app_context():
        payment = Payment.query.get(first_payment_id)
        assert payment is not None
        assert payment.status == 'paid'
        assert payment.payment_date is not None

    _logout(client)
    _login(client, 'landlord_pay')

    second_payment_id = payments_payload['payments'][1]['id']
    overdue_resp = client.put(f'/api/payments/{second_payment_id}/overdue')
    assert overdue_resp.status_code == 200
    assert overdue_resp.get_json()['payment']['status'] == 'overdue'

    generate_resp = client.post(f'/api/payments/contracts/{contract_id}/generate')
    assert generate_resp.status_code == 200
    assert generate_resp.get_json()['created_count'] == 0


def test_payments_admin_can_view_contracts(app, client):
    _, _, contract_id = _seed_contract_fixture(app)

    with app.app_context():
        admin = _create_user('admin_pay', 'admin', '2026531900', '13800000003', '110101199001010003')
        db.session.add(admin)
        db.session.commit()

    _login(client, 'admin_pay')

    contracts_resp = client.get('/api/payments/contracts')
    assert contracts_resp.status_code == 200
    assert contracts_resp.get_json()['total'] == 1

    payments_resp = client.get(f'/api/payments/contract/{contract_id}')
    assert payments_resp.status_code == 200
    assert payments_resp.get_json()['total'] == 2
