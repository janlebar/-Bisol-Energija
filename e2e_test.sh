#!/usr/bin/env bash
set -euo pipefail

# End-to-end test: build Docker image, run API, import CSVs, create invoice, download PDF

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
IMAGE_NAME="bisol-energija-test:latest"
CONTAINER_NAME="bisol-energija-test"
BASE_URL="http://localhost:8000"
OUTPUT_DIR="$ROOT_DIR/test-output"

cleanup() {
	set +e
	if docker ps -a --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
		echo "Stopping container ${CONTAINER_NAME}..."
		docker stop "${CONTAINER_NAME}" >/dev/null 2>&1 || true
	fi
}
trap cleanup EXIT

require_cmd() {
	if ! command -v "$1" >/dev/null 2>&1; then
		echo "Error: required command '$1' not found in PATH" >&2
		exit 1
	fi
}

# Basic requirements on host
require_cmd docker
require_cmd curl

mkdir -p "$OUTPUT_DIR"

echo "Building Docker image: ${IMAGE_NAME} ..."
docker build -t "$IMAGE_NAME" "$ROOT_DIR"

# Ensure no old container is running
if docker ps --format '{{.Names}}' | grep -q "^${CONTAINER_NAME}$"; then
	echo "Container ${CONTAINER_NAME} already running, stopping it first..."
	docker stop "$CONTAINER_NAME" >/dev/null
fi

echo "Starting container: ${CONTAINER_NAME} ..."
docker run --rm -d \
	--name "$CONTAINER_NAME" \
	-p 8000:8000 \
	"$IMAGE_NAME" >/dev/null

# Wait for API readiness
printf "Waiting for API to be ready at %s" "$BASE_URL"
for i in $(seq 1 60); do
	if curl -sSf "$BASE_URL/api" >/dev/null 2>&1; then
		echo "\nAPI is ready."
		break
	fi
	printf "."
	sleep 2
	if [ "$i" -eq 60 ]; then
		echo "\nAPI did not become ready in time." >&2
		exit 1
	fi
done

# Helper to extract .id from JSON either via jq or sed fallback
parse_id() {
	if command -v jq >/dev/null 2>&1; then
		jq -r '.id'
	else
		sed -n 's/.*"id"[[:space:]]*:[[:space:]]*\([0-9][0-9]*\).*/\1/p'
	fi
}

# 1) Create a customer
CUSTOMER_PAYLOAD='{"name":"Test Customer","address":"Test Street 1","tax_id":"SI00000000","meter_id":"MTR-TEST-001"}'
echo "Creating test customer..."
CREATE_CUSTOMER_RESP=$(curl -sS -X POST "$BASE_URL/customers/" \
	-H 'Content-Type: application/json' \
	-d "$CUSTOMER_PAYLOAD")
CUSTOMER_ID=$(echo "$CREATE_CUSTOMER_RESP" | parse_id)
if [[ -z "${CUSTOMER_ID:-}" ]]; then
	echo "Failed to parse customer id from response: $CREATE_CUSTOMER_RESP" >&2
	exit 1
fi
echo "Customer created with id=${CUSTOMER_ID}"

# 2) Import all CSVs from data/
echo "Importing CSV meter readings..."
shopt -s nullglob
CSV_FILES=("$ROOT_DIR"/data/naloga-lokacija-*.csv)
if [ ${#CSV_FILES[@]} -eq 0 ]; then
	echo "No CSV files found under $ROOT_DIR/data (expected naloga-lokacija-*.csv)" >&2
	exit 1
fi
TOTAL_INSERTED=0
TOTAL_SKIPPED=0
for csv in "${CSV_FILES[@]}"; do
	echo "Uploading: $(basename "$csv")"
	RESP=$(curl -sS -X POST "$BASE_URL/readings/import/$CUSTOMER_ID" \
		-F "file=@$csv;type=text/csv")
	# Extract simple counts with jq or sed
	if command -v jq >/dev/null 2>&1; then
		INS=$(echo "$RESP" | jq -r '.inserted // 0')
		SKP=$(echo "$RESP" | jq -r '.skipped // 0')
	else
		INS=$(echo "$RESP" | sed -n 's/.*"inserted"[[:space:]]*:[[:space:]]*\([0-9][0-9]*\).*/\1/p')
		SKP=$(echo "$RESP" | sed -n 's/.*"skipped"[[:space:]]*:[[:space:]]*\([0-9][0-9]*\).*/\1/p')
		INS=${INS:-0}
		SKP=${SKP:-0}
	fi
	echo "Inserted: $INS, Skipped: $SKP"
	TOTAL_INSERTED=$((TOTAL_INSERTED + INS))
	TOTAL_SKIPPED=$((TOTAL_SKIPPED + SKP))
 done
 echo "Total readings inserted: $TOTAL_INSERTED, skipped: $TOTAL_SKIPPED"

# 3) Create an invoice that spans all possible dates to include all readings
PERIOD_START="1900-01-01T00:00:00"
PERIOD_END="2100-01-01T00:00:00"
INVOICE_PAYLOAD=$(printf '{"customer_id":%s,"period_start":"%s","period_end":"%s"}' "$CUSTOMER_ID" "$PERIOD_START" "$PERIOD_END")
echo "Creating invoice..."
CREATE_INVOICE_RESP=$(curl -sS -X POST "$BASE_URL/invoices/" \
	-H 'Content-Type: application/json' \
	-d "$INVOICE_PAYLOAD")
INVOICE_ID=$(echo "$CREATE_INVOICE_RESP" | parse_id)
if [[ -z "${INVOICE_ID:-}" ]]; then
	echo "Failed to parse invoice id from response: $CREATE_INVOICE_RESP" >&2
	exit 1
fi
echo "Invoice created with id=${INVOICE_ID}"

# 4) Generate and download the invoice PDF
PDF_PATH="$OUTPUT_DIR/invoice_${INVOICE_ID}.pdf"
echo "Downloading invoice PDF to: $PDF_PATH"
curl -sS -o "$PDF_PATH" "$BASE_URL/invoices/$INVOICE_ID/pdf"

if [ ! -s "$PDF_PATH" ]; then
	echo "Failed to download a valid PDF (file is missing or empty): $PDF_PATH" >&2
	exit 1
fi

echo "Success! PDF saved at: $PDF_PATH" 