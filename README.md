# AWS Batch ML Lab

Poligon do nauki pełnego cyklu batch ML i stopniowego wdrażania kontroli związanych z AI Act.
Pierwszy przykład: **churn na danych syntetycznych**. Baseline nie jest deklarowany jako zgodny z AI Act i nie służy do decyzji dotyczących ludzi.

## Co działa lokalnie

Generowanie danych -> walidacja -> podział train/test -> standaryzacja i regresja logistyczna -> ocena -> kandydat -> jawne zatwierdzenie -> scoring.

- Trening i scoring są osobnymi poleceniami. Scoring wymaga zatwierdzonej konkretnej wersji.
- Model zapisujemy jako JSON z parametrami, bez pickle.
- Manifesty zawierają hashe danych/modelu, konfigurację, wersje zależności i identyfikator uruchomienia.
- Wyniki są w Parquet. Nowe uruchomienie dostaje nowy identyfikator; nie nadpisuje poprzedniego.
- Przygotowana infrastruktura CDK: S3, sieć, role IAM, AWS Batch Fargate, logi CloudWatch i osobne workflow Step Functions.

## Uruchomienie w PowerShell

Python 3.12. Aktywacja venv nie jest potrzebna.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -c requirements-lock.txt -e ".[dev]"
.venv\Scripts\python.exe -m batch_ml generate --output artifacts/data/train.parquet
.venv\Scripts\python.exe -m batch_ml generate --output artifacts/data/score.parquet --seed 43 --unlabeled
.venv\Scripts\python.exe -m batch_ml train --input artifacts/data/train.parquet --run-id train-001
Get-Content artifacts/runs/train-001/metrics.json
.venv\Scripts\python.exe -m batch_ml approve --model-run-id train-001 --reviewer magda
.venv\Scripts\python.exe -m batch_ml score --input artifacts/data/score.parquet --model-run-id train-001 --run-id score-001
```

Przed `approve` sprawdź raport i manifest modelu. Nazwa reviewer jest lokalną deklaracją, nie uwierzytelnieniem.
Przy powtórzeniu użyj nowych ścieżek danych i identyfikatorów; istniejące pliki celowo powodują błąd.

```powershell
.venv\Scripts\python.exe -m pytest -q tests/test_core.py tests/test_cli.py tests/test_aws_runner.py
# Pełny zestaw, w tym synteza CDK: wymaga Node.js 22 w PATH
# Na tym komputerze przygotowano przenośny Node w .tools:
$env:PATH = "$PWD\.tools;" + $env:PATH
.venv\Scripts\python.exe -m pytest -q
```

Linux/macOS: zamień `.venv\Scripts\python.exe` na `.venv/bin/python`.

`requirements-lock.txt` zapisuje wersje ze zweryfikowanego środowiska i służy jako zestaw ograniczeń instalacji. Pełny przebieg demonstracyjny jest już zapisany lokalnie jako `artifacts/runs/demo-train-001/` i `artifacts/scores/demo-score-001/` (1000 predykcji). Zatwierdzenie `codex-demo` dotyczy wyłącznie demonstracji.

## Jak się uczyć na baseline

1. Przeczytaj manifest i raport w `artifacts/runs/train-001/`.
2. Zmień próg jakości w `configs/churn.yaml`; zobacz odrzucenie modelu.
3. Spróbuj scoringu bez zatwierdzenia albo po zmianie modelu; pipeline ma odmówić działania.
4. Zmień dane lub seed i porównaj nowe uruchomienie z poprzednim.
5. Wybierz kolejne zagadnienie z [backlogu](docs/learning-backlog.md), opisz wymaganie w Spec Kit i dopiero dodaj kontrolę.

## Dokumentacja i granice

- [Specyfikacja](specs/001-batch-ml-baseline/spec.md), [plan](specs/001-batch-ml-baseline/plan.md), [zadania](specs/001-batch-ml-baseline/tasks.md), [wyniki walidacji](specs/001-batch-ml-baseline/validation.md).
- [Przygotowanie AWS](docs/aws.md) — **nie wdrożono infrastruktury**.
- [Backlog nauki i governance](docs/learning-backlog.md).
- [Historia wcześniejszego SaleScore](docs/history/salescore-spec-v2.md).

Ten etap nie zawiera Glue, Managed MLflow, harmonogramów, powiadomień SNS, autoryzacji lokalnych reviewerów ani kompletnej dokumentacji zgodności. AWS adapter jest testowany offline; działanie na prawdziwym koncie wymaga osobnego wdrożenia i weryfikacji. Syntetyczny AUC nie mierzy jakości na realnych klientach. Losowy holdout zastąpimy walidacją czasową przy danych historycznych.

## Planowany kolejny etap

[Założenia dotyczące Iceberga, Ossie, Dockera i Evidently](docs/planned-lakehouse-ml.md) obejmują historyczne cechy, wykonywalne definicje, przenośne kontenery i monitoring batch. Dokument opisuje plan rozwoju tego repozytorium.
