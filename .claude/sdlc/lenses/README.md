# Review lenses

Short checklists the verifier (and team lead) open only when a diff touches that area, so reviews get specialist
depth without loading every checklist every time. Pick by what the diff touches:

| Lens | Open when the diff… |
|---|---|
| `silent-failures.md` | does I/O, network, files, database, sync, queues, or has try/catch / promise chains |
| `database.md` | touches SQL, an ORM model, a migration, an index or a transaction |
| `security.md` | touches auth, permissions, input from users/devices/network, secrets, file paths, crypto, or logs user data |
| `typescript-async.md` | changes `.ts`/`.tsx` with async code, promises, or shared types |
| `react.md` | changes `.tsx`/`.jsx` components or hooks |
| `api.md` | adds or changes an HTTP/IPC/RPC endpoint or its request/response shape |

Add a lens for your stack the same way: one file, about 15 lines, concrete failure patterns only.
Review approach adapted from ECC (github.com/affaan-m/ECC, MIT).
