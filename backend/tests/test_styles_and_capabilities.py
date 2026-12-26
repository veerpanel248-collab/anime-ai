def test_health_reports_demo_mode(client):
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["ai_provider"] == "demo"
    assert body["is_demo_mode"] is True


def test_ten_anime_styles_returned(client):
    resp = client.get("/api/v1/styles")
    assert resp.status_code == 200
    styles = resp.json()
    assert len(styles) == 10
    ids = {s["id"] for s in styles}
    expected = {
        "japanese-anime",
        "studio-ghibli",
        "3d-anime",
        "realistic-anime",
        "manga-style",
        "cartoon-anime",
        "cyberpunk-anime",
        "dark-anime",
        "watercolor-anime",
        "fantasy-anime",
    }
    assert ids == expected


def test_capabilities_include_demo_banner_and_nine_stages(client):
    resp = client.get("/api/v1/capabilities")
    assert resp.status_code == 200
    data = resp.json()
    assert data["is_demo_mode"] is True
    assert data["demo_banner"] and "DEMO MODE" in data["demo_banner"]
    assert data["supported_formats"] == ["MP4", "MOV", "WebM"]
    assert len(data["processing_stages"]) == 9
    assert [r["id"] for r in data["supported_resolutions"]] == ["720p", "1080p", "1440p", "2160p"]
    res_by_id = {r["id"]: r for r in data["supported_resolutions"]}
    assert res_by_id["720p"]["premium"] is False
    assert res_by_id["1080p"]["premium"] is False
    assert res_by_id["1440p"]["premium"] is True
    assert res_by_id["2160p"]["premium"] is True
