PY = .venv/bin/python
.PHONY: setup earth render
setup: $(PY) work/globe.dylib
	uv pip install --python $(PY) -r requirements.txt
	mkdir -p work/checks work/art

$(PY):
	uv venv --python 3.13 .venv

work/globe.dylib: work/gpu.mm
	xcrun clang++ -O3 -std=c++17 -fobjc-arc -dynamiclib -framework Metal -framework Foundation $< -o $@

earth: work/globe.dylib
	$(PY) work/textures.py
	shasum -a 256 -c docs/earth.sha256

render: work/globe.dylib
	$(PY) work/avalon.py

.PHONY: portrait
portrait: work/globe.dylib
	$(PY) work/bounce18.py

.PHONY: studies demo test
studies:
	./tools/worktrees.sh

demo:
	@mkdir -p .local
	$(PY) work/photos.py --library demo scan --demo --tags > .local/demo.json
	@echo "Open .local/photos/demo/index.html to make a selection."

test:
	$(PY) -m unittest discover -s tests -v
