from backend.engine import Cinema
from backend.profiles import Profiles


def check():
    cinema = Cinema()
    profiles = Profiles(cinema)
    for name in ("Ngô Thanh Vân", "The Creator", "Netflix", "Gareth Edwards"):
        result = cinema.ask(name)
        key = result["context"]
        assert cinema.name(key) == name
        graph = profiles.network(key)
        ids = [node["id"] for node in graph["nodes"]]
        assert ids[0] == key and len(set(ids)) == len(ids)
        assert len(graph["edges"]) == len(graph["sources"]) == len(profiles.credits[key])
        for edge, source in zip(graph["edges"], graph["sources"]):
            a, b = edge["source"], edge["target"]
            assert key in (a, b) and a in ids and b in ids
            assert cinema.refs[a, edge["role"], b] == source
    film = cinema.ask("The Creator")["context"]
    director = cinema.ask("Gareth Edwards")["context"]
    roles = {e["role"] for e in profiles.network(film)["edges"] if e["source"] == director}
    assert {"DIRECTED", "PRODUCED"} <= roles
    answer = cinema.ask("Ngô Thanh Vân và Gareth Edwards có liên hệ gì qua The Creator?")
    assert answer["context"] == film
    assert [e["role"] for e in answer["edges"]] == ["ACTED_IN", "DIRECTED", "PRODUCED"]
    assert all(ref["target"] == film for ref in answer["sources"])
    assert not cinema.ask("Ngô Thanh Vân và Gareth Edwards đóng chung The Creator?")["edges"]
    assert not cinema.ask("Ngô Thanh Vân và Gareth Edwards có liên hệ gì qua Barbie?")["edges"]
    assert not cinema.ask("Beast")["nodes"]
    assert profiles.network("missing") is None
    print("Chat graph OK")


if __name__ == "__main__":
    check()
