// Loaded into Next.js by a test: each limit of time that the server sets with AbortSignal.timeout is a fifth as long, so nobody waits 15 seconds for a Supabase that never answers.
const real = AbortSignal.timeout.bind(AbortSignal);
AbortSignal.timeout = (milliseconds) => real(Math.ceil(milliseconds / 5));
