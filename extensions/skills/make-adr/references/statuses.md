<div align = "center">

# Statuses

</div>

<div align = "justify">

Every record carries one status in `ADR Status`, and its row in the index shows the matching flag. The status is set at
the **Confirm** step of the loop, and the tasks **Accept**, **Deprecate**, and **Supersede** change it (see
[SKILL.md](../SKILL.md)).

<div align = "center">

| `ADR Status` | Index Flag | Meaning |
| :---: | :---: | --- |
| `PROPOSED` | 🚧 | Settled with the user and waiting for the approval of others; the text may still change, with no new date |
| `ACCEPTED` | ✅ | In force |
| `DEPRECATED` | ❌ | No longer applies, and no record replaces it |
| `SUPERSEDED (ADR-XXXXX)` | 🛠️ | Replaced by the newer record named in the brackets |

</div>

  * An accepted record keeps everything it says: nothing in it is reworded or removed, apart from a typo, a broken
    link, and a proposed addition, which stays open until it is accepted and then loses its `(Proposed)` marker. It
    grows only by dated additional changes (see **Add or Supersede** in [SKILL.md](../SKILL.md)), and its status,
    tags, links, and remark change.
  * A proposed record may be edited until it is accepted, and no edit writes a new date into it, not even one that adds
    a decision (see **Editing a Proposed Record** in [record](record.md)). When the edit touches the decision itself,
    run the loop again. Accepting it changes the status and the index flag, and completes a supersede that waited for it
    (see **Proposed Records** in [SKILL.md](../SKILL.md)).
  * A record in another layout changes its status where it states it, such as under its `## Status` heading.
  * A superseded or deprecated record carries a **remark** as the first line of its body, inside the `justify` div, so
    that a reader meets it before the decision. Ask for the reason when the user gave none:
    `**Superseded On:** YYYY-MM-DD - by [ADR-00012](00012-use-a-self-hosted-auth-service.md): <the reason>`, or
    `**Deprecated On:** YYYY-MM-DD - <the reason>`. A record that was proposed gets the dated remark too, because it is
    no longer proposed.
  * Superseded means a newer record takes its place; deprecated means it stops applying and nothing replaces it.
  * The template has no rejected status. A proposal that is turned down is deprecated the same way.

</div>
