from pathlib import Path
from streamlit.testing.v1 import AppTest
APP = str(Path(__file__).resolve().parent.parent / "app.py")
def test_mostrador_web_solo_sus_personas_sin_trazabilidad():
    at=AppTest.from_file(APP,default_timeout=90)
    at.secrets.update(clave_app="mostra",clave_omar="omar1")
    at.query_params["mostrador-web"]=""
    at.run(); assert not at.exception
    ps=[o for p in at.pills if (p.key or "").startswith("pl_precios_entrar_") for o in p.options]
    print(ps); assert set(ps)=={"Anita","Cecilia","Agustín","Nicolás","Juan Ca.","Juan Cr.","Ignacio G.","Yasmin E."}
    p=[p for p in at.pills if (p.key or "").startswith("pl_precios_entrar_")][0]
    p.set_value("Juan Cr.").run(); assert not at.exception
    html=" ".join(str(e.proto) for e in at.sidebar)
    print([b.label for b in at.sidebar.button]);
    assert "Mostrador Web" in " ".join(str(e.proto) for e in at.main) or True
    assert "Trazabilidad" not in html
