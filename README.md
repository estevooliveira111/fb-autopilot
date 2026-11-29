# fb-autos

Robô que usa o **celular Android plugado no PC** para:

1. responder automaticamente quem manda mensagem no Messenger, uma única vez por pessoa,
   com o link do Instagram;
2. aceitar automaticamente as novas solicitações de amizade;
3. aceitar aos poucos as solicitações que já estavam pendentes.

Funciona no **macOS (MacBook)** e no **Ubuntu**. Planejamento em `PLANO.md` e `.todo.md`
(arquivos locais, fora do Git).

> ⚠️ Automação em perfil pessoal viola os Termos do Facebook. O robô usa limites baixos,
> pausas aleatórias e para sozinho por 24h se o Facebook pedir verificação, mas o risco existe.

---

## 1. Preparar o celular (igual nos dois sistemas)

1. *Configurações → Sobre o telefone →* toque 7× em **Número da versão**.
2. *Opções do desenvolvedor →* ative **Depuração USB** e **Permanecer ativo**.
3. Remova o PIN ou padrão de bloqueio de tela.
4. *Bateria →* deixe **Facebook** e **Messenger** como "Não otimizar".
5. *Play Store →* desative a atualização automática do Facebook e do Messenger.
6. Deixe os dois apps em **português** e logados na conta.

## 2. Instalar

### macOS (MacBook)

```bash
# precisa do Homebrew: https://brew.sh
./scripts/setup.sh
```

### Ubuntu

```bash
sudo apt install -y git make
./scripts/setup.sh
# saia e entre de novo na sessão (para o grupo plugdev valer)
```

Depois, nos dois sistemas:

```bash
adb devices                          # toque em "Permitir" no celular
uv run python -m uiautomator2 init   # instala o agente no celular
make test-device                     # confere se o celular está pronto
```

## 3. Configurar

Edite `config.yaml`. O mais importante:

| Campo | O que faz |
|---|---|
| `reply_message` | A resposta automática |
| `dry_run` | `true` = só registra no log o que faria. **Comece assim** e mude para `false` depois de conferir |
| `friends.max_per_hour` / `max_per_day` | Limite de amizades aceitas |
| `messenger.max_per_hour` | Limite de respostas |
| `active_hours` | Horário em que o robô trabalha |

Alertas no Telegram (opcional): defina as variáveis `TELEGRAM_TOKEN` e `TELEGRAM_CHAT_ID`.

## 4. Rodar

**No terminal**, para testar (Ctrl+C para parar):

```bash
make start
```

**Em segundo plano**, inicia com o PC e reinicia sozinho se cair:

```bash
make service-install     # macOS: launchd   |  Ubuntu: systemd (usuário)
make service-status
make service-uninstall
```

### Impedir que o PC durma

- **macOS:** o serviço já roda com `caffeinate -s`, que impede o repouso enquanto está na tomada.
  Para garantir: `sudo pmset -c sleep 0`.
- **Ubuntu:** o serviço já roda com `systemd-inhibit`. Num notebook com a tampa fechada,
  coloque `HandleLidSwitch=ignore` em `/etc/systemd/logind.conf` e rode
  `sudo systemctl restart systemd-logind`.

## 5. Logs e resultados

| | macOS | Ubuntu |
|---|---|---|
| Log do robô | `logs/fb_autos.log` | `logs/fb_autos.log` |
| Log do serviço | `logs/service.*.log` | `journalctl --user -u fb-autos -f` |
| Screenshots de erro | `logs/screenshots/` | `logs/screenshots/` |

Resumo do dia (quantos foram aceitos e respondidos):

```bash
uv run python -c "from datetime import datetime; from fb_autos.storage import Storage; print(Storage('data/fb_autos.db').stats(datetime.now()))"
```

## 6. Quando o Facebook mudar o layout

1. Capture a tela que quebrou:
   `uv run python -c "from fb_autos.device import connect; print(connect().dump_xml())" > tests/fixtures/screens/<tela>.xml`
2. Ajuste `src/fb_autos/selectors.py`.
3. Rode `make check` e `make test-device`.

## 7. Desenvolvimento

```bash
make check        # lint + testes de unidade (obrigatório antes de commit)
make test-device  # testes no celular real
make check-all    # tudo (obrigatório antes de fechar uma fase)
```

O pre-commit roda `make check` em todo commit. O CI roda nos dois sistemas, macOS e Ubuntu.
