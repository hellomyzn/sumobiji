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
	@echo "[1/5] footprints を pull しています..."
	git -C $(dir $(FOOTPRINTS_DIR)) pull
	@echo "[2/5] コンテナを起動しています..."
	@make up
	@echo "Waiting for container to be ready..."
	@sleep 2
	@echo "[3/5] tune_keywords.py を実行しています(キーワード集計・レポート生成)..."
	docker compose exec workspace bash -c "python tools/tune_keywords.py"
	@echo "[4/5] コンテナを停止しています..."
	@make down
	@echo "[5/5] Claude による分析を実行しています(LLM呼び出しのため数分かかる場合があります)..."
	claude --add-dir $(FOOTPRINTS_DIR) -p "$(FOOTPRINTS_DIR)/keyword_analysis/latest_report.md と $(FOOTPRINTS_DIR)/keyword_analysis/keyword_scores.json を読んで、(1) REMOVE候補のキーワードについて具体的な改善案(削除/言い換え/分割)と理由、(2) 現在の評価基準・閾値(ノイズ率50%、アイデア紐付きスコア1.0未満など)が実データに対して妥当か、改善余地があれば src/tools/tune_keywords.py の集計ロジック・閾値の変更案も提案してください。config/keywords.py・tune_keywords.pyは編集しないでください。" --verbose --output-format=stream-json | jq -r 'if .type == "assistant" then (.message.content[] | if .type == "tool_use" then "🔧 " + .name + ((.input.description // .input.command // "") | if . == "" then "" else ": " + . end) elif .type == "text" then .text else empty end) elif .type == "result" then "✅ 完了(" + (.duration_ms | tostring) + "ms)" else empty end'
	@echo "[完了] make keyword が終了しました。"
