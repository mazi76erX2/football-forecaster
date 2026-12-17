// Minimal stand-in for TanStack Start's createServerFn so the handler code stays
// runtime-agnostic. In Next.js these functions are only called from route handlers.
type Handler<Data, Result> = (ctx: { data: Data }) => Promise<Result>;

class ServerFnBuilder<Data> {
  constructor(private readonly validate: (d: unknown) => Data) {}

  inputValidator<Next>(validate: (d: unknown) => Next) {
    return new ServerFnBuilder<Next>(validate);
  }

  handler<Result>(fn: Handler<Data, Result>): (input: { data: unknown }) => Promise<Result> {
    return async (input) => fn({ data: this.validate(input.data) });
  }
}

export function createServerFn(_options?: { method?: "GET" | "POST" }) {
  return new ServerFnBuilder<unknown>((d) => d);
}
