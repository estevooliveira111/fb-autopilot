# Telas salvas (XML)

⚠️ **Provisórias.** Foram geradas pelo celular falso (`uv run python -m tests.fakes.render_fixtures`)
antes de inspecionar o celular real.

Na **Fase 1**, substitua cada arquivo pela tela real, capturada com:

```bash
uv run python -c "from fb_autos.device import connect; print(connect().dump_xml())" > tests/fixtures/screens/<tela>.xml
```

Depois ajuste `src/fb_autos/selectors.py` e o `tests/fakes/fake_device.py` até `make test` ficar verde.
