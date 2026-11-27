# GGT learning pipeline entry points (run from anywhere: make -C flipcut/timelapse/ggt_learning <target>)
PY ?= python3
NICE ?= nice -n 15
# Reference MP4 dirs for the measure stage (not committed; download with yt-dlp, see README_REPRO.md)
GGT_REF_DIR ?= $(or $(FLIPCUT_GGT_REF_DIR),/workspace/research/ggt_refs)
GGT_EXTRA_DIRS ?= /workspace/research/ggt_batch2
EXTRA_ARGS = $(foreach d,$(GGT_EXTRA_DIRS),--extra-mp4-dir $(d))

.PHONY: presets-measure presets check-presets rules test deps linework check-linework checklist batch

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

test:
	$(PY) -m pytest -q tests
