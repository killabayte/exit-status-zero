.PHONY: build demo test verify ui baseline parity

build:
	go build -o bin/esz ./cmd/esz

demo: build
	./bin/esz demo

test:
	go test -count=1 ./...

verify: build
	go vet ./...
	go test -count=1 -race ./...
	./bin/esz demo

ui:
	./node_modules/.bin/tsc --target es2022 --module es2022 --strict --skipLibCheck --outDir dist web/dashboard.ts

baseline:
	npm run typecheck
	npm test
	npm run poc
	npm run demo

parity: build
	sh scripts/parity.sh
