import json

from ordernoise import analyze, exam, table


def _tiny_table(n=6):
    arms = [a for a, _, _ in exam.arms()]
    rows_a = [[1, 0, 1, 1, 0, 1, 1, 1, 1] for _ in range(n)]
    rows_b = [[0, 1, 0, 1, 1, 0, 1, 0, 1] for _ in range(n)]
    return {"arms": arms, "n_items": n,
            "models": {"a": {"model_id": "a", "rows": rows_a},
                       "b": {"model_id": "b", "rows": rows_b},
                       "empty": {"model_id": "e", "rows": [[None] * 9 for _ in range(n)]}}}


def test_analyze_cli_writes_json_and_figure(tmp_path, capsys):
    t = tmp_path / "t.json"
    t.write_text(json.dumps(_tiny_table()), encoding="utf-8")
    out = tmp_path / "analysis.json"
    analyze.main(["--table", str(t), "--out", str(out), "--fig"])
    res = json.loads(out.read_text(encoding="utf-8"))
    assert set(res) == {"a", "b"}  # the all-missing model is skipped
    assert (tmp_path / "fig_order_vs_requery.png").exists()
    assert "model pairs whose ranking flips" in capsys.readouterr().out


def test_table_cli(tmp_path):
    cache = tmp_path / "cache.json"
    cache.write_text("{}", encoding="utf-8")
    out = tmp_path / "table.json"
    table.main([str(cache), "-o", str(out)])
    t = json.loads(out.read_text(encoding="utf-8"))
    assert t["n_items"] == 240 and len(t["models"]) == 12
