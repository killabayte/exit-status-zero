.PHONY: build demo test verify ui baseline parity publish-site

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

# GitHub Pages serves the branch gh-pages. It gets the folder site/ of the merged main.
publish-site:
	git fetch origin main
	commit=$$(git commit-tree -m "The site of $$(git rev-parse --short FETCH_HEAD)" FETCH_HEAD:site) && \
	git push --force origin "$$commit:refs/heads/gh-pages"
