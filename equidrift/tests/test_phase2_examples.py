import json

from equidrift.method.demo import run


def test_examples_regenerate_deterministically(tmp_path):
    run(output_dir=tmp_path/'first');run(output_dir=tmp_path/'second')
    first={str(p.relative_to(tmp_path/'first')):p.read_bytes() for p in (tmp_path/'first').rglob('*') if p.is_file()}
    second={str(p.relative_to(tmp_path/'second')):p.read_bytes() for p in (tmp_path/'second').rglob('*') if p.is_file()}
    assert first==second
    assert all(not json.loads(v)['decision']['executed_update'] for k,v in first.items() if k.endswith('/evidence.json'))
