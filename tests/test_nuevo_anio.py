import datetime
import nuevo_anio


def test_objetivo_es_medianoche_argentina():
    ar = datetime.timezone(datetime.timedelta(hours=-3))
    assert nuevo_anio.OBJETIVO_UTC_MS == int(datetime.datetime(2027, 1, 1, tzinfo=ar).timestamp() * 1000)


def test_script_trae_objetivo_y_textos():
    assert str(nuevo_anio.OBJETIVO_UTC_MS) in nuevo_anio.SCRIPT and "2027" in nuevo_anio.SCRIPT
