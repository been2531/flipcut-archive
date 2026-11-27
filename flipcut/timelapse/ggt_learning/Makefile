# GGT learning pipeline entry points (run from anywhere: make -C flipcut/timelapse/ggt_learning <target>)
PY ?= python3
NICE ?= nice -n 15
# Reference MP4 dirs for the measure stage (not committed; download with yt-dlp, see README_REPRO.md)
GGT_REF_DIR ?= $(or $(FLIPCUT_GGT_REF_DIR),/workspace/research/ggt_refs)
GGT_EXTRA_DIRS ?= /workspace/research/ggt_batch2
EXTRA_ARGS = $(foreach d,$(GGT_EXTRA_DIRS),--extra-mp4-dir $(d))

.PHONY: presets-measure presets check-presets rules test deps bot-tables check-bot-tables bot-qc bot-sheets linework check-linework checklist batch episode check-episode

deps:
	$(PY) -m pip install -r requirements.txt

# Stage 1+2: measure MP4s (slow) and aggregate -> geoglobetales_presets.json
presets-measure:
	$(NICE) $(PY) extract_ggt_presets.py --mp4-dir $(GGT_REF_DIR) $(EXTRA_ARGS) --out geoglobetales_presets.json

# Stage 2 only: re-aggregate from committed per_video_measurements (deterministic, no MP4s)
presets:
	$(PY) extract_ggt_presets.py --from-measurements geoglobetales_presets.json --out geoglobetales_presets.json

check-presets:
	$(PY) check_presets.py
	$(PY) build_rules_ranges.py --check

rules:
	$(PY) build_rules_ranges.py

# Thin-line policy (measurement lines) + its reproducibility gate
linework:
	$(PY) measure_linework.py $(if $(GGT_REF_DIR),--mp4-dir $(GGT_REF_DIR),)

check-linework:
	$(PY) measure_linework.py --check

# QC checklist doc + machine-readable criteria
checklist:
	$(PY) qc_checklist.py

# 30-case batch quality battery -> BATCH_QC_REPORT.md + batch_qc_sheet.png
batch:
	$(PY) batch_qc.py --out-dir $(PWD)/batch_out

# One episode from a spec file: narration timing -> camera plan -> plates/borders -> assets ->
# captions -> audio -> mp4 + QC sidecars. No AI call; timing comes from the spec's committed file.
#   make episode SPEC=episodes/red_sea.yaml
#   make episode SPEC=episodes/panama_canal.yaml PLATES_DIR=batch_out/plates
SPEC ?= episodes/red_sea.yaml
PLATES_DIR ?= $(PWD)/batch_out/plates
OUT_DIR ?= $(PWD)/out
episode:
	$(PY) episode_render.py --spec $(SPEC) --plates-dir $(PLATES_DIR) \
	    --out-mp4 $(OUT_DIR)/$$($(PY) -c "import yaml,sys;print(yaml.safe_load(open('$(SPEC)'))['id'])").mp4 \
	    --work-dir $(OUT_DIR)/work/$$($(PY) -c "import yaml,sys;print(yaml.safe_load(open('$(SPEC)'))['id'])")

check-episode:
	$(PY) episode_render.py --spec $(SPEC) --check

test:
	$(PY) -m pytest -q tests

# --- the five 2026-11-27 bot requests -------------------------------------------------
# Learned tables (attack effects, vessel water, text styles, asset placement, reference
# extras) are generated from build_learned_bot_requests.py; --check is the byte-exact gate.
bot-tables:
	$(PY) build_learned_bot_requests.py

check-bot-tables:
	$(PY) build_learned_bot_requests.py --check

bot-qc:
	$(PY) episode_render.py --spec episodes/red_sea.yaml --qc-only
	$(PY) episode_render.py --spec episodes/panama_canal.yaml --qc-only

bot-sheets:
	$(PY) make_bot_requests_sheets.py --out $(PWD)/bot_out \
	    --ours red_sea=$(PWD)/bot_out/red_sea.mp4 panama_canal=$(PWD)/bot_out/panama_canal.mp4
