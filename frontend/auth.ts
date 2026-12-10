import NextAuth from "next-auth";
import CredentialsProvider from "next-auth/providers/credentials";

const RAW_BACKEND_URL = process.env.BACKEND_URL || process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
const BACKEND_URL = RAW_BACKEND_URL.replace("://localhost:", "://127.0.0.1:").replace(/\/$/, "");

export const { handlers, auth, signIn, signOut } = NextAuth({
  pages: {
    signIn: "/",
  },
  session: { strategy: "jwt" },
  providers: [
    CredentialsProvider({
      name: "Credentials",
      credentials: {
        email: { label: "Email or Username", type: "text", placeholder: "you@example.com" },
        password: { label: "Password", type: "password" },
      },
      async authorize(credentials) {
        if (!credentials?.email || !credentials?.password) {
          return null;
        }

        const identifier = String(credentials.email).trim();
        const password = String(credentials.password);

        // Authenticate via unified FastAPI backend (works with both PostgreSQL and SQLite fallback)
        try {
          const loginRes = await fetch(`${BACKEND_URL.replace(/\/$/, "")}/api/auth/login-json`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ username: identifier, password }),
            cache: "no-store",
          });
          if (!loginRes.ok) {
            return null;
          }
          const tokenData = await loginRes.json();
          const meRes = await fetch(`${BACKEND_URL.replace(/\/$/, "")}/api/auth/me`, {
            headers: { Authorization: `Bearer ${tokenData.access_token}` },
            cache: "no-store",
          });
          if (!meRes.ok) {
            return null;
          }
          const user = await meRes.json();
          return {
            id: user.id,
            email: user.email,
            name: user.display_name || user.username || user.email,
            role: user.role || "player",
          };
        } catch (err) {
          console.error("Auth backend error:", err);
          return null;
        }
      },
    }),
  ],
  callbacks: {
    async jwt({ token, user }) {
      if (user) {
        token.role = (user as { role?: string }).role || "player";
        token.id = user.id;
      }
      return token;
    },
    async session({ session, token }) {
      if (session.user) {
        session.user.role = (token.role as string) || "player";
        session.user.id = (token.id as string) || "";
      }
      return session;
    },
  },
});
