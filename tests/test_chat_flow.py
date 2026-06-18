from werkzeug.security import generate_password_hash

from app.extensions import db
from app.models import Conversation, Listing, Message, User


def _seed_users_and_listing(app):
    with app.app_context():
        landlord = User(
            username='landlord_chat',
            password_hash=generate_password_hash('pass123456'),
            role='landlord',
            is_active=True,
        )
        tenant = User(
            username='tenant_chat',
            password_hash=generate_password_hash('pass123456'),
            role='tenant',
            is_active=True,
        )
        db.session.add_all([landlord, tenant])
        db.session.flush()

        listing = Listing(
            landlord_id=landlord.id,
            title='Chat Test Listing',
            description='Listing for chat flow tests',
            price=1800,
            address='Test Street 100',
            district='Test District',
            house_type='1室1厅',
            status='available',
        )
        db.session.add(listing)
        db.session.commit()

        return landlord.id, tenant.id, listing.id


def _login(client, username, password='pass123456'):
    resp = client.post(
        '/api/auth/login',
        json={'username': username, 'password': password},
    )
    assert resp.status_code == 200


def test_conversation_is_persistent_per_listing_landlord_tenant(app, client):
    landlord_id, tenant_id, listing_id = _seed_users_and_listing(app)

    _login(client, 'tenant_chat')
    r1 = client.get(f'/api/services/conversations/listing/{listing_id}')
    assert r1.status_code == 200
    conv1 = r1.get_json()['conversation']

    r2 = client.get(f'/api/services/conversations/listing/{listing_id}')
    assert r2.status_code == 200
    conv2 = r2.get_json()['conversation']

    assert conv1['id'] == conv2['id']

    with app.app_context():
        conv = Conversation.query.get(conv1['id'])
        assert conv is not None
        assert conv.listing_id == listing_id
        assert conv.landlord_id == landlord_id
        assert conv.tenant_id == tenant_id


def test_send_list_and_mark_read_flow(app, client):
    _, _, listing_id = _seed_users_and_listing(app)

    # Tenant creates/gets conversation
    _login(client, 'tenant_chat')
    conv_resp = client.get(f'/api/services/conversations/listing/{listing_id}')
    conversation_id = conv_resp.get_json()['conversation']['id']

    # Tenant sends a message
    send_resp = client.post(
        f'/api/services/conversations/{conversation_id}/messages',
        json={'content': 'Hello landlord'},
    )
    assert send_resp.status_code == 201
    payload = send_resp.get_json()['data']
    assert payload['conversation_id'] == conversation_id
    assert payload['content'] == 'Hello landlord'

    # Tenant can see message in history
    history_resp = client.get(f'/api/services/conversations/{conversation_id}/messages?per_page=20')
    assert history_resp.status_code == 200
    history = history_resp.get_json()['messages']
    assert any(m['content'] == 'Hello landlord' for m in history)

    # Switch user to landlord and mark as read
    logout_resp = client.post('/api/auth/logout')
    assert logout_resp.status_code == 200
    _login(client, 'landlord_chat')

    # Landlord should see tenant message via listing conversation API
    landlord_conv_resp = client.get(f'/api/services/conversations/listing/{listing_id}')
    assert landlord_conv_resp.status_code == 200
    landlord_data = landlord_conv_resp.get_json()
    assert landlord_data['conversation']['id'] == conversation_id
    assert any(m['content'] == 'Hello landlord' for m in landlord_data['messages'])

    # Landlord should see conversation in notifications center
    conv_list_resp = client.get('/api/notifications/conversations')
    assert conv_list_resp.status_code == 200
    conv_items = conv_list_resp.get_json()['data']['conversations']
    assert any(c['conversation_id'] == conversation_id for c in conv_items)

    mark_resp = client.post(f'/api/services/conversations/{conversation_id}/read')
    assert mark_resp.status_code == 200
    marked = mark_resp.get_json()['marked']
    assert marked >= 1

    with app.app_context():
        unread = Message.query.filter_by(conversation_id=conversation_id, is_read=False).count()
        assert unread == 0
