# La Deuxième Flotte — raccourcis. `make` ou `make help` pour la liste.
SHELL := /bin/bash
.DEFAULT_GOAL := help

# Jouer ouvre le client et la base du dossier du projet, pas ceux d'une copie de travail (.claude/worktrees/…) :
# lancées depuis une copie, ces commandes sont relancées dans le dossier du projet.
MAIN_DIR  := $(patsubst %/.git,%,$(shell git rev-parse --path-format=absolute --git-common-dir 2>/dev/null))
PLAY_GOALS := $(filter $(notdir $(wildcard flavors/*)) run client use,$(MAKECMDGOALS))
ifneq ($(and $(PLAY_GOALS),$(MAIN_DIR),$(filter-out $(MAIN_DIR),$(CURDIR))),)
$(firstword $(MAKECMDGOALS)):
	@echo "Dossier du projet : $(MAIN_DIR)"; $(MAKE) -C "$(MAIN_DIR)" $(MAKECMDGOALS)
$(wordlist 2,99,$(MAKECMDGOALS)): ; @:
else
JAR       := $(firstword $(wildcard server/target/araknemu-*-jar-with-dependencies.jar))
LOG_FILE  := logs/server.log
# Flavor active (jeu joué) et sa base : lues par scripts/env.sh (FLAVOR, sinon .flavor, sinon « dofus »)
FLAVOR_ENV := $(shell bash -c 'source scripts/env.sh >/dev/null && echo "$$FLAVOR $$DB_NAME"')
FLAVORS   := $(notdir $(wildcard flavors/*))
ifeq ($(strip $(FLAVOR_ENV))$(filter use $(FLAVORS),$(MAKECMDGOALS)),)
$(error Jeu (flavor) introuvable : voir FLAVOR ou le fichier .flavor ; disponibles : $(notdir $(wildcard flavors/*)))
endif
ACTIVE_FLAVOR := $(word 1,$(FLAVOR_ENV))
DB_NAME   := $(word 2,$(FLAVOR_ENV))

.PHONY: $(FLAVORS) _flavor_client help run start stop restart status logs debug client build test convert reset-db reload-data smoke login bot bot-run configure-client patch-client unpatch-client install-ffdec install-upscaler gm use flavor flavor-client check-confort

help: ## Affiche cette aide
	@for f in $(FLAVORS); do printf "  \033[1mmake %-17s\033[0m %s\n" "$$f" "Jouer à « $$f » en une commande : arrête le serveur, change de jeu, démarre, ouvre le client"; done
	@grep -hE '^[a-zA-Z_-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  \033[1mmake %-17s\033[0m %s\n", $$1, $$2}'

# make dofus / make flotte (une cible par dossier de flavors/) : RÉSERVÉ À L'HUMAIN (ouvre le client Flash).
# Ne redémarre pas le serveur s'il tourne déjà sur ce jeu ; crée le client du jeu s'il manque.
$(FLAVORS):
	@if pgrep -x "Flash Player" >/dev/null; then \
	  echo "La fenêtre du jeu est ouverte : ferme-la (clic dessus puis ⌘ Cmd + Q), puis relance : make $@"; exit 1; fi
	@if [ "$(ACTIVE_FLAVOR)" != "$@" ] || ! lsof -nP -iTCP:5555 -sTCP:LISTEN >/dev/null 2>&1; then $(MAKE) -s stop; fi
	@echo "$@" > .flavor
	@FLAVOR=$@ $(MAKE) -s flavor _flavor_client start
	@FLAVOR=$@ ./scripts/start-client.sh

_flavor_client:
	@c="$$(bash -c 'source scripts/env.sh >/dev/null && echo "$$CLIENT_DIR"')"; \
	f="$$(bash -c 'source scripts/env.sh >/dev/null && echo "$$FLAVOR"')"; \
	if ! test -f "$$c/loader.swf"; then echo "Client de ce jeu absent : création (environ 4 minutes, une seule fois)…"; ./scripts/make-flavor-client.sh; \
	elif [ -n "$$(find mods/client scripts/patch-client* scripts/client-files.sh scripts/swf.py scripts/flavor_maps.py "flavors/$$f/client.env" "flavors/$$f/client" "flavors/$$f/sql" -type f -newer "$$c/loader.swf" 2>/dev/null | head -1)" ]; then \
	  echo "Mods, textes ou cartes du client modifiés : mise à jour du client (quelques minutes)…"; ./scripts/patch-client.sh; fi

run: start client ## Tout lancer : build/DB si besoin, serveur en arrière-plan, puis le client Flash

start: _jar _config _db ## Démarre le serveur en arrière-plan (attend 4444 + 5555)
	@if lsof -nP -iTCP:5555 -sTCP:LISTEN >/dev/null 2>&1; then echo "Serveur déjà lancé (4444/5555)."; exit 0; fi; \
	mkdir -p logs; \
	nohup ./scripts/start-server.sh > $(LOG_FILE) 2>&1 & pid=$$!; \
	echo -n "Démarrage du serveur"; \
	for i in $$(seq 1 120); do \
	  if lsof -nP -iTCP:4444 -sTCP:LISTEN >/dev/null 2>&1 && lsof -nP -iTCP:5555 -sTCP:LISTEN >/dev/null 2>&1 && grep -q "Araknemu started" $(LOG_FILE); then \
	    echo " OK ($${i}s) — logs : make logs"; exit 0; fi; \
	  if grep -qE "FATAL|Exception in thread" $(LOG_FILE) || ! kill -0 $$pid 2>/dev/null; then echo " ÉCHEC"; grep -v "^\s*at " $(LOG_FILE) | tail -15; $(MAKE) -s stop; exit 1; fi; \
	  echo -n "."; sleep 1; \
	done; echo " délai dépassé, voir $(LOG_FILE)"; exit 1

stop: ## Arrête le serveur
	@if pgrep -f jar-with-dependencies >/dev/null; then \
	  pkill -f jar-with-dependencies; \
	  for i in $$(seq 1 20); do pgrep -f jar-with-dependencies >/dev/null || break; sleep 0.5; done; \
	  pgrep -f jar-with-dependencies >/dev/null && pkill -9 -f jar-with-dependencies; \
	  echo "Serveur arrêté."; \
	else echo "Aucun serveur lancé."; fi

restart: stop start ## Redémarre le serveur

status: ## État du serveur, des ports, de la base et du client
	@echo "Version : $$(bash -c 'source scripts/env.sh >/dev/null && project_version') (CHANGELOG.md)"
	@echo "Jeu (flavor) : $(ACTIVE_FLAVOR) — changer : make use F=<jeu> ($(FLAVORS))"
	@if lsof -nP -iTCP:5555 -sTCP:LISTEN >/dev/null 2>&1; then echo "Serveur : EN LIGNE (PID $$(pgrep -f jar-with-dependencies | tr '\n' ' '))"; else echo "Serveur : arrêté"; fi
	@lsof -nP -iTCP -sTCP:LISTEN 2>/dev/null | awk '/:4444|:5555/{print "  écoute " $$9}'
	@echo "Base $(DB_NAME) : $$(mariadb -N $(DB_NAME) -e 'SELECT COUNT(*) FROM maps' 2>/dev/null || echo '?') cartes, $$(mariadb -N $(DB_NAME) -e 'SELECT COUNT(*) FROM PLAYER' 2>/dev/null || echo '?') personnages"
	@c="$$(bash -c 'source scripts/env.sh >/dev/null && echo "$$CLIENT_DIR"')"; test -f "$$c/loader.swf" && echo "Client : présent ($$c)" || echo "Client : ABSENT ($$c ; make flavor-client)"
	@test -d "tools/Flash Player.app" && echo "Flash Player : présent" || echo "Flash Player : ABSENT (./scripts/install-flash.sh)"

logs: ## Suit les logs du serveur (Ctrl+C pour quitter)
	@tail -n 50 -f $(LOG_FILE)

debug: stop _jar _config _db ## Serveur au premier plan + paquets réseau dans server/logs/network-debug.log
	./scripts/start-server.sh --debug

client: ## Lance le client Flash (serveur requis)
	@lsof -nP -iTCP:4444 -sTCP:LISTEN >/dev/null 2>&1 || { echo "Serveur non lancé : make start (ou make run)"; exit 1; }
	./scripts/start-client.sh

build: ## Compile Araknemu (JDK 17, sans Checker Framework)
	./scripts/build.sh -q

test: ## Tests JUnit ciblés : make test T=NomDuTest
	@test -n "$(T)" || { echo "usage : make test T=NomDuTest"; exit 2; }
	./scripts/test.sh $(T)

convert: ## Conversion StarLoco -> build/seed-araknemu.sql (+ docs/conversion-report.md)
	python3 -I scripts/convert_starloco.py

reset-db: _stopped ## Recrée la base (conversion + seed + compte test). EFFACE les personnages !
	./scripts/reset-db.sh

reload-data: _stopped ## Reconvertit et recharge les données de jeu (sorts, monstres, cartes…) en GARDANT les personnages
	./scripts/reset-db.sh --keep-players

smoke: _stopped _jar _config ## Smoke-test : boot + login test/test, puis arrêt (serveur arrêté requis)
	./scripts/smoke-boot.sh --keep
	@python3 -I scripts/smoke-login.py; r=$$?; kill $$(lsof -nP -tiTCP:5555 -sTCP:LISTEN); exit $$r

login: ## Teste le login realm test/test sans client (serveur lancé)
	python3 -I scripts/smoke-login.py

bot: ## Bot Cra headless (compte bot) : MOVES déplacements A* sur sa carte (serveur lancé)
	python3 -I scripts/bot.py walk --moves $(or $(MOVES),5)

bot-run: ## Bot Cra autonome : FIGHTS combats (Astrub puis Tainéla, sorts, banque) (serveur lancé)
	python3 -I scripts/bot.py run --fights $(or $(FIGHTS),10)

configure-client: ## (Re)configure client/config.xml et FlashPlayerTrust
	./scripts/configure-client.sh

patch-client: ## Applique correctifs + mods client de mods/client/mods.env (repart des originaux, idempotent)
	./scripts/patch-client.sh

check-confort: ## Vérifie que chaque feature de confort est partagée par tous les jeux
	@python3 -I scripts/check-confort.py

unpatch-client: ## Restaure les SWF d'origine du client (SHA-256 vérifiés)
	./scripts/unpatch-client.sh

gm: ## Compte maître de jeu (téléportation : Maj + double-clic sur la carte) : make gm [U=test] [P=1]
	./scripts/set-account-permissions.sh $(or $(U),test) $(or $(P),1)

install-ffdec: ## Installe ffdec 26.5.0 (compilateur AS2) dans tools/ffdec/
	./scripts/install-ffdec.sh

install-upscaler: ## Installe Real-ESRGAN (images Full HD, MOD_FULL_HD) dans tools/realesrgan/
	./scripts/install-upscaler.sh

flavor: ## Affiche le jeu actif (flavor) et les jeux disponibles
	@bash -c 'source scripts/env.sh && echo "Jeu actif : $$FLAVOR ($$FLAVOR_TITLE) — base $$DB_NAME, client $$CLIENT_DIR"'
	@echo "Disponibles : $$(ls flavors | tr '\n' ' ')"

use: _stopped ## Change de jeu : make use F=<jeu>, liste : make flavor (serveur arrêté ; personnages de chaque jeu conservés)
	@test -n "$(F)" || { echo "usage : make use F=<jeu> ($(FLAVORS))"; exit 2; }
	@test -f "flavors/$(F)/flavor.env" || { echo "Jeu inconnu : $(F) (disponibles : $$(ls flavors | tr '\n' ' '))"; exit 2; }
	@echo "$(F)" > .flavor
	@FLAVOR="$(F)" $(MAKE) -s flavor

flavor-client: ## Prépare le client du jeu actif (clone instantané de client/ + patchs ; idempotent)
	./scripts/make-flavor-client.sh

# --- prérequis internes (construits seulement si absents) ---
.PHONY: _jar _config _db _stopped
_stopped:
	@if lsof -nP -iTCP:5555 -sTCP:LISTEN >/dev/null 2>&1; then echo "Arrête d'abord le serveur : make stop"; exit 1; fi

# Le serveur lancé avec ce JAR est arrêté avant recompilation : sinon il garderait l'ancien code, sur un JAR remplacé.
_jar:
	@if [ -z "$(JAR)" ] || [ -n "$$(find server/src/main server/pom.xml -newer "$(JAR)" -type f 2>/dev/null | head -1)" ]; then \
	  pid=$$(lsof -nP -tiTCP:5555 -sTCP:LISTEN); \
	  if [ -n "$$pid" ] && ps -o command= -p "$$pid" | grep -qF "$(CURDIR)/server/target/"; then \
	    echo "Code du serveur modifié : arrêt du serveur en cours, recompilation, puis redémarrage…"; kill "$$pid"; \
	    for i in $$(seq 1 60); do kill -0 "$$pid" 2>/dev/null || break; sleep 0.5; done; fi; \
	  echo "Compilation du serveur (sources modifiées)…"; ./scripts/build.sh -q >/dev/null && echo "JAR à jour."; fi

_config:
	@test -f server/config.ini || { cp server/config.ini.example server/config.ini; echo "server/config.ini créé depuis l'exemple"; }

_db:
	@mariadb -N $(DB_NAME) -e 'SELECT 1 FROM maps LIMIT 1' >/dev/null 2>&1 || { echo "Base $(DB_NAME) absente : création…"; ./scripts/reset-db.sh; }
	@bash -c 'source scripts/env.sh && warn_old_data'

endif
