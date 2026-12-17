include .env
export $(shell sed 's/=.*//' .env)

up:
	docker compose up -d --build
down:
	docker compose down
build:
	docker compose build --no-cache --force-rm
exec:
	docker compose exec workspace bash
logs:
	docker compose logs -f
run:
	@make up
	@echo "Waiting for container to be ready..."
	@sleep 2
	docker compose exec workspace bash -c "python main.py"
	@make down
test:
	@make up
	@echo "Waiting for container to be ready..."
	@sleep 2
	docker compose exec workspace bash -c "pytest"
	@make down
lint:
	@make up
	@echo "Waiting for container to be ready..."
	@sleep 2
	docker compose exec workspace bash -c "ruff check . && mypy ."
	@make down
check:
	@make up
	@echo "Waiting for container to be ready..."
	@sleep 2
	docker compose exec workspace bash -c "python tools/check_settings.py"
	@make down
keyword:
	git -C $(dir $(FOOTPRINTS_DIR)) pull
	@make up
	@echo "Waiting for container to be ready..."
	@sleep 2
	docker compose exec workspace bash -c "python tools/tune_keywords.py"
	@make down
	claude -p "footprints/sumobiji/keyword_analysis/latest_report.md と footprints/sumobiji/keyword_analysis/keyword_scores.json を読んで、(1) REMOVE候補のキーワードについて具体的な改善案(削除/言い換え/分割)と理由、(2) 現在の評価基準・閾値(ノイズ率50%、アイデア紐付きスコア1.0未満など)が実データに対して妥当か、改善余地があれば src/tools/tune_keywords.py の集計ロジック・閾値の変更案も提案してください。config/keywords.py・tune_keywords.pyは編集しないでください。"
