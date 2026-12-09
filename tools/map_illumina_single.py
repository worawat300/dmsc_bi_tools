#!/usr/bin/env python3
import os
from dmsc_common import MappingApp, launch, run_command, prepare_reads, remove_joined, for_each, threads_each


class IlluminaSingleApp(MappingApp):
    TITLE = "Illumina Single-End Mapping"
    DESCRIPTION = "Map single-end Illumina reads to a reference with minimap2 (-ax sr)"
    BADGE = "SE"

    def job(self, task, p):
        os.makedirs(p["out_dir"], exist_ok=True)
        items, _, cleanup = prepare_reads(task, p, p["fastq_dir"], paired=False)
        if not items:
            return task.fatal("No FASTQ files (.fastq, .fq, .gz) found with the chosen 'Files per sample' layout.")
        log_path = os.path.join(p["out_dir"], "mapping_log.txt")

        task.log(f"Reference: {p['ref']}")
        task.log(f"Output:    {p['out_dir']}")
        task.log(f"Samples:   {len(items)}   Threads: {p['threads']}   At once: {p.get('workers', 1)}")

        t = threads_each(p)
        with open(log_path, "w") as log:
            def work(item):
                base, path = item
                out_sam = os.path.join(p["out_dir"], base + ".sam")
                with open(out_sam, "w") as sam:
                    rc = run_command(task, ["minimap2", "-ax", "sr", "-t", t, p["ref"], path],
                                     stdout=sam, log_fh=log)
                log.write(f"{base} mapping {'completed successfully' if rc == 0 else 'FAILED'}.\n")
                task.item_done(base, rc)

            for_each(task, [(n, (n, f)) for n, f in items], work, p.get("workers", 1), "Mapping ")
        remove_joined(task, cleanup)

        task.log(f"Log saved to {log_path}")


if __name__ == "__main__":
    launch(IlluminaSingleApp)
