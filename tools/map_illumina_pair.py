#!/usr/bin/env python3
import os
import re
from dmsc_common import MappingApp, launch, run_command, prepare_reads, remove_joined, for_each, threads_each

# จับคู่ R1/R2 จากท้ายชื่อไฟล์ เช่น
#   S1_R1.fastq.gz, S1_R1_001.fastq.gz, SRR123_1.fq, sample.2.fastq
PAIR_RE = re.compile(
    r"^(?P<prefix>.+)[._]R?(?P<read>[12])(?:_\d{3})?\.(?:fastq|fq)(?:\.gz)?$",
    re.IGNORECASE,
)


def find_pairs(names):
    pairs, unmatched = {}, []
    for name in names:
        m = PAIR_RE.match(name)
        if m:
            pairs.setdefault(m["prefix"], {})["R" + m["read"]] = name
        else:
            unmatched.append(name)
    return pairs, unmatched


class IlluminaPairedApp(MappingApp):
    TITLE = "Illumina Paired-End Mapping"
    DESCRIPTION = "Pair R1/R2 FASTQ files automatically and map with minimap2 (-ax sr)"
    BADGE = "PE"
    PAIRED = True

    def job(self, task, p):
        os.makedirs(p["out_dir"], exist_ok=True)
        items, _, cleanup = prepare_reads(task, p, p["fastq_dir"], paired=True)
        if not items:
            return task.fatal("No complete R1/R2 pairs found with the chosen 'Files per sample' layout.")
        complete = {name: {"R1": r1, "R2": r2} for name, (r1, r2) in items}

        log_path = os.path.join(p["out_dir"], "mapping_log.txt")

        task.log(f"Reference: {p['ref']}")
        task.log(f"Output:    {p['out_dir']}")
        task.log(f"Pairs:     {len(complete)}   Threads: {p['threads']}   At once: {p.get('workers', 1)}")

        t = threads_each(p)
        with open(log_path, "w") as log:
            def work(item):
                prefix, rp = item
                task.log(f"{prefix} R1: {os.path.basename(rp['R1'])}", "muted")
                task.log(f"{prefix} R2: {os.path.basename(rp['R2'])}", "muted")
                out_sam = os.path.join(p["out_dir"], f"{prefix}.sam")
                with open(out_sam, "w") as sam:
                    rc = run_command(task, ["minimap2", "-ax", "sr", "-t", t, p["ref"],
                                            rp["R1"], rp["R2"]],
                                     stdout=sam, log_fh=log)
                log.write(f"{prefix} mapping {'completed successfully' if rc == 0 else 'FAILED'}.\n")
                task.item_done(prefix, rc)

            for_each(task, [(k, (k, v)) for k, v in complete.items()], work, p.get("workers", 1), "Mapping ")
        remove_joined(task, cleanup)

        task.log(f"Log saved to {log_path}")


if __name__ == "__main__":
    launch(IlluminaPairedApp)
