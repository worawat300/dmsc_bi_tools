#!/usr/bin/env python3
import os
from dmsc_common import MappingApp, launch, run_command, list_fastq, strip_fastq_ext


class NanoporeMapApp(MappingApp):
    TITLE = "Nanopore Mapping"
    DESCRIPTION = "Map Oxford Nanopore long reads to a reference with minimap2 (map-ont)"
    BADGE = "ONT"
    OUTPUT_LABEL = "Output SAM folder"

    def job(self, task, p):
        files = list_fastq(p["fastq_dir"])
        if not files:
            return task.fatal("No FASTQ files (.fastq, .fq, .gz) found in the selected folder.")
        os.makedirs(p["out_dir"], exist_ok=True)
        log_path = os.path.join(p["out_dir"], "minimap2_run.log")

        task.log(f"Reference: {p['ref']}")
        task.log(f"Output:    {p['out_dir']}")
        task.log(f"Samples:   {len(files)}   Threads: {p['threads']}")

        with open(log_path, "a") as log:
            for i, name in enumerate(files, 1):
                if task.cancelled:
                    break
                base = strip_fastq_ext(name)
                task.step(i, len(files), f"Mapping {base}")
                out_sam = os.path.join(p["out_dir"], base + ".sam")
                log.write(f"\n==== Processing {name} ====\n")
                rc = run_command(task, ["minimap2", "-ax", "map-ont", "-t", p["threads"], "-o", out_sam,
                                        p["ref"], os.path.join(p["fastq_dir"], name)], log_fh=log)
                log.write(f"{'Finished' if rc == 0 else 'Error processing'} {name}\n")
                task.item_done(base, rc)

        task.log(f"Log saved to {log_path}")


if __name__ == "__main__":
    launch(NanoporeMapApp)
