from settings import Settings


def test_settings_load() -> None:
    settings = Settings()
    assert settings.ENVIRONMENT == "test"
    assert settings.APP_NAME == "MLOps"
    assert settings.API_KEY == "your_api_key_here"
    assert settings.PASSWORD == "your_password_here"


# Point 6.6 doesn't describe which functionality the tests should cover.
