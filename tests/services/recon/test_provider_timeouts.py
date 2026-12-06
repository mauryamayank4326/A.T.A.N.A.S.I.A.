
import pytest

from app.services.recon.provider_timeouts import ProviderTimeoutConfig


def test_default_timeout_values_are_positive():
    config = ProviderTimeoutConfig()

    assert config.connect > 0
    assert config.read > 0
    assert config.write > 0
    assert config.pool > 0


def test_timeout_config_creates_httpx_timeout():
    config = ProviderTimeoutConfig(
        connect=2.0,
        read=8.0,
        write=4.0,
        pool=1.0,
    )

    timeout = config.to_httpx_timeout()

    assert timeout.connect == 2.0
    assert timeout.read == 8.0
    assert timeout.write == 4.0
    assert timeout.pool == 1.0


@pytest.mark.parametrize(
    "value",
    [0, -1, -0.5],
)
def test_non_positive_timeout_is_rejected(value):
    with pytest.raises(ValueError):
        ProviderTimeoutConfig(connect=value)
