// Whether Supabase's own web access is kept from our tables.
import pg from "pg";
import { optionsFor } from "../../shared/database.ts";

// Views and the like have no row level security, so for them only the rights count. A right can be on a single column.
const OPEN = `
  with ours as (
    select oid, relname, relkind, relrowsecurity from pg_class
    where relnamespace = 'public'::regnamespace and relkind in ('r', 'p', 'v', 'm', 'f')
  )
  select format('The table %s has no row level security.', relname) as sentence
  from ours where relkind in ('r', 'p') and not relrowsecurity
  union all
  select format('%s has the right %s on %s.', rolname, name, relname)
  from ours, pg_roles, unnest(array['SELECT', 'INSERT', 'UPDATE', 'DELETE', 'TRUNCATE', 'REFERENCES', 'TRIGGER', 'MAINTAIN']) as name
  where rolname in ('anon', 'authenticated', 'service_role') and case
    when name in ('SELECT', 'INSERT', 'UPDATE', 'REFERENCES') then has_any_column_privilege(pg_roles.oid, ours.oid, name)
    else has_table_privilege(pg_roles.oid, ours.oid, name) end
  order by 1`;

/** Looks at every table in "public", and gives a sentence for each thing that is open; none when all is closed.
 * @param address of the database, as the app's user */
export async function whatIsOpen(address: string): Promise<string[]> {
  const client = new pg.Client(optionsFor(address, 5000));
  client.on("error", () => undefined); // the question under way fails with the same error
  await client.connect();
  try {
    return (await client.query(OPEN)).rows.map(({ sentence }) => sentence);
  } finally {
    await client.end();
  }
}
