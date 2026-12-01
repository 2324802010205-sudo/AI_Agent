import hashlib
import io
import json
from pathlib import Path
from zipfile import ZipFile

from agentscope import deployment
from agentscope.experiments import mcp_server


async def test_research_writes_compare_the_running_build_before_dispatch(setup):
    _, client = setup
    health = (await client.get('/api/health')).json()
    assert health['research_protocol'] == 'autonomous-v2'
    assert health['research_contract'] == 1
    assert health['backend_build_id'].startswith('source-sha256:')
    assert health['mcp_server_sha256'] == hashlib.sha256(Path(mcp_server.__file__).read_bytes()).hexdigest()
    assert health['research_entry_points']['functional'] == 'autonomous-v2'

    origin = 'http://localhost:1420'
    headers = {
        'Origin': origin,
        deployment.PROTOCOL_HEADER: health['research_protocol'],
        deployment.BUILD_HEADER: health['backend_build_id'],
    }
    for path in (
        '/api/conversations/missing/messages', '/api/experiments', '/api/research/functional',
        '/api/isolated-lab/trials', '/api/isolated-lab/suites', '/api/evaluation/prepare',
        '/api/evaluation/missing/run', '/api/evaluation/arithmetic/conformance',
        '/api/lab/plans', '/api/lab/plans/missing/run', '/api/skills/missing/isolated-reviews',
    ):
        for supplied in ({'Origin': origin}, {**headers, deployment.BUILD_HEADER: 'old-build'}):
            blocked = await client.post(path, json={}, headers=supplied)
            assert blocked.status_code == 409, (path, blocked.text)
            assert blocked.json()['deployment']['backend_build_id'] == health['backend_build_id']
            assert blocked.headers['Access-Control-Allow-Origin'] == origin
    accepted = await client.post('/api/experiments', json={}, headers=headers)
    assert accepted.status_code == 422, accepted.text


async def test_reexport_preserves_historical_zip_and_records_current_exporter(setup):
    app, client = setup
    identifier = 'a' * 32
    service = app.state.experiments
    folder = service.folder(identifier)
    folder.mkdir(parents=True)
    legacy = {'id': identifier, 'state': 'completed'}
    (folder / 'manifest.json').write_text(json.dumps(legacy), encoding='utf-8')
    historical = folder.with_suffix('.zip')
    with ZipFile(historical, 'w') as archive:
        archive.writestr('manifest.json', json.dumps(legacy))
    original = historical.read_bytes()

    exported = await client.get(f'/api/experiments/{identifier}/export')
    assert exported.status_code == 200, exported.text
    with ZipFile(io.BytesIO(exported.content)) as archive:
        assert json.loads(archive.read('manifest.json')) == legacy
        metadata = json.loads(archive.read('deployment.json'))
        assert metadata['exported_by'] == deployment.identity()
        assert metadata['recorded_protocol'] is None
        assert metadata['recorded_execution'] is None
    assert historical.read_bytes() == original
