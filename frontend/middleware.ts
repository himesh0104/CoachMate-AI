import NextAuth from "next-auth"
import type { NextAuthConfig } from "next-auth"

// We use a dummy provider just to satisfy NextAuth config in Edge
export const authConfig = {
  providers: [],
  callbacks: {
    authorized({ auth, request: { nextUrl } }) {
      const isLoggedIn = !!auth?.user
      const isPublicRoute = ['/', '/login', '/register', '/api/stripe/webhook'].includes(nextUrl.pathname)
      
      if (!isPublicRoute && !isLoggedIn) {
        return false // Redirect to sign-in
      }

      // Role based routing removed so all users can access Coach Tools for now

      return true
    },
  },
} satisfies NextAuthConfig

export default NextAuth(authConfig).auth

export const config = {
  matcher: ['/((?!api|_next/static|_next/image|favicon.ico).*)'],
}
