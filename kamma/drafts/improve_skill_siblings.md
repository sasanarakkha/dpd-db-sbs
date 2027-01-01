# Draft: a simple `/pipeline-improvement` for the course repo and study-tools

Agreed with the owner on 2027-01-01. For `/kamma:1-plan`, after step 4 of the order for `/pipeline-improvement` in `kamma/roadmap.md`
(check of the skill itself), once its fixes are in. Earlier, faults that are not found yet would be copied. No GitHub issue.

## The need

`dpd-pali-courses` and `sasanarakkha/study-tools` have far fewer scripts than dpd-db (about 44 and 32, without tests, counted
2027-01-01), but a simple version of the skill would help there, too. An improvement of one skill should reach the other.

## Two skills, not three

- dpd-db keeps its own skill: much of it is about upstream's files, the copies and `registry.json`.
- The other two share one simple version. The originals lie in `dpd-pali-courses`, and study-tools has symlinks to them, as it already
  has for `kamma/audit/` and `kamma/edits/`. Each repo has its own `log.md`, `ideas.md` and `suggestions/`.

| Part | Simple version |
| --- | --- |
| `audit` | yes |
| `project` | yes, the whole repo at once, without a choice of chains |
| apply suggestions, `improve`, lessons | yes, shorter |
| upstream, registry, copies | no |
| review one by one with the owner | no |

What lies between dpd-db and study-tools (the decks) is checked in one place only: the chain `decks` in dpd-db.

## How improvements are passed on

Nothing is changed directly in the other repo's guides or programs: another session may work there, and the change would be untested.
The last step of `improve`, in both skills, asks: "Does this help the other skill?" If yes, it adds one line to the `lessons.md` there:

- `- <date>, from <repo> <commit>, copy: <what changed and why>`: take it almost as it is.
- `- <date>, from <repo> <commit>, adapt: <what changed and why>`: it needs thought.

The next `improve` there tests it and asks the owner. A line that came from the other skill is not sent back.

## To change in dpd-db

- `kamma/improve/improve.md`: the new last step, and how to handle lines that came from the other skill.
- `kamma/improve/pipeline.md`, "Lessons about this skill": today it allows only what happened in this run. Allow these lines, too.

## Not checked

- The scripts of the two repos were only counted, not read. Which parts they need is settled in the plan.
- `audit_status.py`, `chain_map.py` and `archive_check.py` read upstream's commit and `registry.json`. Open: a smaller copy or a new program.
- Programs reached through a symlink must find the repo they are started in, not the one where the original lies. Try this first.
- Where the one shared `lessons.md` lies (probably with the originals), and who commits a line written into another repo.
