import os
import tempfile
from unittest.mock import patch
from configuration.Configuration import Configuration

with tempfile.TemporaryDirectory() as directory:
    path = os.path.join(directory, 'credential.json')
    def config():
        c = Configuration()
        c.CACHE_PATH = path
        c.tydom_ip = '192.168.10.20'
        c.tydom_mac = '001A25000000'
        c.tydom_password = 'configured-placeholder'
        c.use_cached_password = True
        c.deltadore_login = None
        c.deltadore_password = None
        return c

    c = config()
    c.deltadore_login = 'test'
    c.deltadore_password = 'test'
    with patch('configuration.Configuration.TydomClient.getTydomCredentials', return_value='test-local-secret') as fetch:
        c.override_configuration_with_deltadore()
        assert fetch.call_count == 1
        assert c.tydom_password == 'test-local-secret'
    assert os.stat(path).st_mode & 0o777 == 0o600

    with patch('configuration.Configuration.TydomClient.getTydomCredentials', side_effect=AssertionError('unexpected network call')):
        c = config()
        c.override_configuration_with_deltadore()
        assert c.tydom_password == 'test-local-secret'
        for key, value in [('tydom_mac', '001A25000001'), ('tydom_ip', '192.168.10.21'), ('tydom_ip', 'mediation.tydom.com'), ('use_cached_password', False)]:
            c = config()
            setattr(c, key, value)
            c.override_configuration_with_deltadore()
            assert c.tydom_password == 'configured-placeholder'
print('Local credential tests passed')
