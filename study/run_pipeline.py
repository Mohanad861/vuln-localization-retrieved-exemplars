"""Convenience launcher: python run_pipeline.py  (= step1 -> step2 -> step3 -> step4).  Safe to re-run: finished runs are skipped."""
import sys
import step1_build_data, step2_run_experiments
step1_build_data.main(); sys.argv = [sys.argv[0]]; step2_run_experiments.main()
import step3_analyze      # analysis runs on import (it reads the finished predictions)
import step4_package; step4_package.main()
