from engine.venues import venue_stats


def test_missing_file(tmp_path):
    assert not venue_stats(tmp_path / "none.csv")["available"]


def test_counts_chases(tmp_path):
    f = tmp_path / "m.csv"
    rows = ["venue,team1,team2,winner,result"]
    rows += ["Ground A,X,Y,Y,normal"] * 4 + ["Ground A,X,Y,X,normal"] * 2 + ["Ground A,X,Y,,no result"]
    rows += ["Ground B,X,Y,Y,normal"] * 2
    f.write_text("\n".join(rows))
    data = venue_stats(f, min_matches=5)
    assert data["available"] and len(data["venues"]) == 1
    v = data["venues"][0]
    assert v["matches"] == 6 and v["chase_wins"] == 4 and v["difficulty"] == "Easy"


def test_missing_columns(tmp_path):
    f = tmp_path / "m.csv"
    f.write_text("ground,winner\nA,B\n")
    assert "missing" in venue_stats(f)["reason"]
