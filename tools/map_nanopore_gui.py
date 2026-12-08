#!/usr/bin/env python3
import os
from dmsc_common import MappingApp, launch, run_command, list_fastq, strip_fastq_ext, for_each, threads_each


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
        task.log(f"Samples:   {len(files)}   Threads: {p['threads']}   At once: {p.get('workers', 1)}")

        t = threads_each(p)
        with open(log_path, "a") as log:
            def work(name):
                base = strip_fastq_ext(name)
                out_sam = os.path.join(p["out_dir"], base + ".sam")
                log.write(f"\n==== Processing {name} ====\n")
                rc = run_command(task, ["minimap2", "-ax", "map-ont", "-t", t, "-o", out_sam,
                                        p["ref"], os.path.join(p["fastq_dir"], name)], log_fh=log)
                log.write(f"{'Finished' if rc == 0 else 'Error processing'} {name}\n")
                task.item_done(base, rc)

            for_each(task, [(strip_fastq_ext(n), n) for n in files], work, p.get("workers", 1), "Mapping ")

        task.log(f"Log saved to {log_path}")


if __name__ == "__main__":
    launch(NanoporeMapApp)
