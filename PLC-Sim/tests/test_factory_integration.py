"""Exercise the installed factory, using only a synthetic device and a temporary directory."""
import ast
import json
from pathlib import Path

import pytest
from plc_sim import cli
from plc_sim.simulation_factory import SimulationFactory


@pytest.fixture
def table(tmp_path, monkeypatch):
    monkeypatch.delenv("PLCSIM_FACTORY_PLC_SOURCE", raising=False)
    path = tmp_path / "fixture.csv"
    path.write_text(
        "变量名,数据类型,NodeId\n"
        "Station.启动触发,BOOL,ns=2;s=Start\n"
        "Station.运行状态,INT,ns=2;s=State\n",
        encoding="utf-8",
    )
    return path


def test_installed_factory_roundtrip(table, tmp_path, capsys):
    out = tmp_path / "out"
    assert cli.main(["factory", "inspect", str(table)]) == 0
    inspected = json.loads(capsys.readouterr().out)
    assert [n["node_id"] for n in inspected["nodes"]] == ["ns=2;s=Start", "ns=2;s=State"]
    assert cli.main(["factory", "build", str(table), "--out", str(out)]) == 0
    exported = json.loads(capsys.readouterr().out)
    assert exported["manifest"]["node_count"] == 2
    assert cli.main(["factory", "validate", exported["spec"]]) == 0
    assert json.loads(capsys.readouterr().out)["ready"] is False
    project = Path(exported["os_package"]) / "generated_fixture"
    for name in ("generated_fixture.py", "plc.py"):
        source = (project / name).read_text(encoding="utf-8")
        reset = next(n for n in ast.walk(ast.parse(source))
                     if isinstance(n, ast.FunctionDef) and n.name == "reset")
        assert isinstance(reset.body[-1], ast.Raise)
        assert "display_name=" in source


def test_factory_copies_only_explicit_driver(table, tmp_path, monkeypatch):
    driver = tmp_path / "driver.py"
    monkeypatch.setenv("PLCSIM_FACTORY_PLC_SOURCE", str(driver))
    factory = SimulationFactory()
    with pytest.raises(FileNotFoundError, match="PLCSIM_FACTORY_PLC_SOURCE"):
        factory.build(table, tmp_path / "missing")
    driver.write_text("# approved test driver\n", encoding="utf-8")
    result = factory.build(table, tmp_path / "explicit")
    generated = Path(result["os_package"]) / "generated_fixture" / "plc.py"
    assert generated.read_text(encoding="utf-8") == driver.read_text(encoding="utf-8")


def test_non_ascii_device_groups_preserve_identity(table, tmp_path):
    table.write_text(
        "变量名,数据类型,NodeId\n"
        "上料.启动触发,BOOL,ns=2;s=Start\n"
        "上料.运行状态,INT,ns=2;s=State\n"
        "下料.运行状态,INT,ns=2;s=Other\n"
        "Station.运行状态,INT,ns=2;s=Ascii\n",
        encoding="utf-8",
    )
    factory = SimulationFactory()
    nodes = factory.inspect(table)["nodes"]
    ids = [node["device_id"] for node in nodes]
    assert ids[0] == ids[1]
    assert ids[0] != ids[2]
    assert ids[3] == "station"
    assert ids == [node["device_id"] for node in factory.inspect(table)["nodes"]]
    result = factory.build(table, tmp_path / "out")
    assert result["manifest"]["device_count"] == 3
