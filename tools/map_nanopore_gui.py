#!/usr/bin/env python3
import os
from dmsc_common import MappingApp, launch, run_command, prepare_reads, remove_joined, for_each, threads_each


class NanoporeMapApp(MappingApp):
    TITLE = "Nanopore Mapping"
    DESCRIPTION = "Map Oxford Nanopore long reads to a reference with minimap2 (map-ont)"
    BADGE = "ONT"
    OUTPUT_LABEL = "Output SAM folder"

    def job(self, task, p):
        os.makedirs(p["out_dir"], exist_ok=True)
        items, _, cleanup = prepare_reads(task, p, p["fastq_dir"], paired=False)
        if not items:
            return task.fatal("No FASTQ files (.fastq, .fq, .gz) found with the chosen 'Files per sample' layout.")
        log_path = os.path.join(p["out_dir"], "minimap2_run.log")

        task.log(f"Reference: {p['ref']}")
        task.log(f"Output:    {p['out_dir']}")
        task.log(f"Samples:   {len(items)}   Threads: {p['threads']}   At once: {p.get('workers', 1)}")

        t = threads_each(p)
        with open(log_path, "a") as log:
            def work(item):
                base, path = item
                out_sam = os.path.join(p["out_dir"], base + ".sam")
                log.write(f"\n==== Processing {base}: {path} ====\n")
                rc = run_command(task, ["minimap2", "-ax", "map-ont", "-t", t, "-o", out_sam,
                                        p["ref"], path], log_fh=log)
                log.write(f"{'Finished' if rc == 0 else 'Error processing'} {base}\n")
                task.item_done(base, rc)

            for_each(task, [(n, (n, f)) for n, f in items], work, p.get("workers", 1), "Mapping ")
        remove_joined(task, cleanup)

        task.log(f"Log saved to {log_path}")


if __name__ == "__main__":
    launch(NanoporeMapApp)
