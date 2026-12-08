"""Pruebas unitarias para el punto de entrada unificado main.py"""
import sys
from pathlib import Path

from main import main


def test_main_no_command_shows_help(monkeypatch, capsys):
    """Comprueba que ejecutar main sin argumentos muestra el mensaje de ayuda"""
    monkeypatch.setattr(sys, "argv", ["main.py"])
    main()

    captured = capsys.readouterr()
    assert "Comandos disponibles" in captured.out or "usage:" in captured.out


def test_main_evaluate_mock(monkeypatch, capsys):
    """Comprueba que el subcomando evaluate ejecuta la tasacion en modo mock"""
    monkeypatch.setattr(sys, "argv", ["main.py", "evaluate", "--mock-ai"])
    main()

    captured = capsys.readouterr()
    assert "RESULTADO DE LA TASACION" in captured.out
    assert "Proveedor de IA: mock" in captured.out


def test_main_preprocess_sample(monkeypatch, tmp_path):
    """Comprueba que el subcomando preprocess genera los archivos de salida simulados"""
    archivo_entrada = tmp_path / "madrid_prueba.csv"
    filas = [
        "PRICE,CONSTRUCTEDAREA,ROOMNUMBER,BATHNUMBER,LATITUDE,LONGITUDE",
        *[
            f"{150000 + indice * 1000},{60 + indice},{1 + indice % 3},"
            f"{1 + indice % 2},40.42,-3.71"
            for indice in range(10)
        ],
    ]
    archivo_entrada.write_text("\n".join(filas), encoding="utf-8")

    directorio_salida = str(tmp_path)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "main.py",
            "preprocess",
            "--input",
            str(archivo_entrada),
            "--sample",
            "10",
            "--mock-geo",
            "--output-dir",
            directorio_salida,
        ],
    )
    main()

    archivo_csv = tmp_path / "madrid_mock_limpio.csv"
    archivo_json = tmp_path / "data_quality_report_mock.json"

    assert archivo_csv.exists()
    assert archivo_json.exists()
