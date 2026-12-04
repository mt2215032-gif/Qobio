import { NextResponse, type NextRequest } from "next/server";

// Fast redirect for signed-out visitors. This only checks that a session
// cookie exists; the backend validates it on every API call. (Signed-in users
// on /login are redirected client-side, so a stale cookie can't cause a loop.)
const PROTECTED = ["/dashboard", "/assistant", "/career", "/business", "/settings"];

export function proxy(request: NextRequest) {
  const { pathname, search } = request.nextUrl;
  const hasSession = request.cookies.has("qubico_session");
  if (!hasSession && PROTECTED.some((p) => pathname === p || pathname.startsWith(`${p}/`))) {
    const url = request.nextUrl.clone();
    url.pathname = "/login";
    url.search = `?next=${encodeURIComponent(pathname + search)}`;
    return NextResponse.redirect(url);
  }
  return NextResponse.next();
}

export const config = {
  matcher: ["/((?!api|_next/static|_next/image|favicon.ico|icon.svg).*)"],
};
