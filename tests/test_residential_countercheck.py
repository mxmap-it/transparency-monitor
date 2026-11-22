import importlib.util
from pathlib import Path

spec = importlib.util.spec_from_file_location(
    "countercheck", Path(__file__).resolve().parents[1] / "tools/residential/countercheck.py")
cc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cc)


def test_sample_is_deterministic_and_bounded():
    urls = [{"item_id": f"id{i}"} for i in range(10)]
    a = cc.sample_of(urls, 2)
    assert len(a) == 2
    assert a == cc.sample_of(list(reversed(urls)), 2)


def test_host_of_tolerates_bad_urls():
    assert cc.host_of("https://WWW.Comune.it/x") == "www.comune.it"
    assert cc.host_of("http://[bad") == ""
