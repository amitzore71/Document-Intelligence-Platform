from app.services.authz_service import AuthzService


def test_authz_blocks_unauthorized_tags() -> None:
    service = AuthzService('{"viewer":["public"],"admin":["*"]}')

    assert service.is_authorized("viewer", ["public"]) is True
    assert service.is_authorized("viewer", ["confidential"]) is False
    assert service.is_authorized("admin", ["confidential"]) is True