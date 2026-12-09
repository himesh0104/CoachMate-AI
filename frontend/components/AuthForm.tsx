"use client"

import * as React from "react"
import { signIn } from "next-auth/react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"

export function AuthForm() {
  const [isLoading, setIsLoading] = React.useState(false)
  const [error, setError] = React.useState<string | null>(null)
  const [success, setSuccess] = React.useState<string | null>(null)

  // Login form state
  const [loginEmail, setLoginEmail] = React.useState("")
  const [loginPassword, setLoginPassword] = React.useState("")

  // Register form state
  const [registerName, setRegisterName] = React.useState("")
  const [registerEmail, setRegisterEmail] = React.useState("")
  const [registerPassword, setRegisterPassword] = React.useState("")

  const apiUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault()
    setError(null)
    setSuccess(null)
    setIsLoading(true)

    try {
      // 1. Authenticate with FastAPI Backend to get JWT access token
      const res = await fetch(`${apiUrl}/api/auth/login-json`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username: loginEmail.trim(),
          password: loginPassword,
        }),
      })

      const data = await res.json()
      if (!res.ok) {
        throw new Error(data.detail || "Invalid email/username or password")
      }

      if (data.access_token) {
        localStorage.setItem("token", data.access_token)
      }

      // 2. Establish NextAuth session for SSR / middleware
      const nextAuthRes = await signIn("credentials", {
        email: loginEmail.trim(),
        password: loginPassword,
        redirect: false,
      })

      if (nextAuthRes?.error) {
        throw new Error("Failed to create session. Please verify your credentials.")
      }

      setSuccess("Login successful! Redirecting to dashboard...")
      window.location.href = "/dashboard"
    } catch (err: any) {
      console.error("Login error:", err)
      setError(err.message || "An unexpected error occurred during login.")
    } finally {
      setIsLoading(false)
    }
  }

  async function handleRegister(e: React.FormEvent) {
    e.preventDefault()
    setError(null)
    setSuccess(null)
    setIsLoading(true)

    try {
      // 1. Register with FastAPI Backend
      const res = await fetch(`${apiUrl}/api/auth/register`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email: registerEmail.trim(),
          username: registerName.trim().toLowerCase().replace(/\s+/g, "_") || registerEmail.split("@")[0],
          display_name: registerName.trim(),
          password: registerPassword,
          role: "player",
        }),
      })

      const data = await res.json()
      if (!res.ok) {
        throw new Error(data.detail || "Registration failed")
      }

      setSuccess("Account created successfully! Signing in...")

      // 2. Obtain JWT access token from FastAPI backend
      const loginRes = await fetch(`${apiUrl}/api/auth/login-json`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username: registerEmail.trim(),
          password: registerPassword,
        }),
      })

      if (loginRes.ok) {
        const loginData = await loginRes.json()
        if (loginData.access_token) {
          localStorage.setItem("token", loginData.access_token)
        }
      }

      // 3. Establish NextAuth session
      const nextAuthRes = await signIn("credentials", {
        email: registerEmail.trim(),
        password: registerPassword,
        redirect: false,
      })

      if (nextAuthRes?.error) {
        console.warn("NextAuth session warning:", nextAuthRes.error)
      }

      window.location.href = "/dashboard"
    } catch (err: any) {
      console.error("Registration error:", err)
      setError(err.message || "An unexpected error occurred during registration.")
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="flex flex-col space-y-6 w-full max-w-[400px]">
      <div className="flex flex-col space-y-2 text-center">
        <h1 className="text-2xl font-semibold tracking-tight">
          Welcome to ChessNova
        </h1>
        <p className="text-sm text-muted-foreground">
          Enter your details below to access your account
        </p>
      </div>

      {error && (
        <div className="p-3 text-sm text-red-400 bg-red-950/40 border border-red-800/60 rounded-md">
          {error}
        </div>
      )}

      {success && (
        <div className="p-3 text-sm text-emerald-400 bg-emerald-950/40 border border-emerald-800/60 rounded-md">
          {success}
        </div>
      )}

      <Tabs defaultValue="login" className="w-full">
        <TabsList className="grid w-full grid-cols-2">
          <TabsTrigger value="login">Login</TabsTrigger>
          <TabsTrigger value="register">Register</TabsTrigger>
        </TabsList>
        <TabsContent value="login">
          <Card>
            <form onSubmit={handleLogin}>
              <CardHeader>
                <CardTitle>Login</CardTitle>
                <CardDescription>
                  Sign in with your email or username and password.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-1">
                  <Label htmlFor="email">Email or Username</Label>
                  <Input 
                    id="email" 
                    type="text" 
                    placeholder="m@example.com"
                    value={loginEmail}
                    onChange={(e) => setLoginEmail(e.target.value)}
                    required
                    disabled={isLoading}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="password">Password</Label>
                  <Input 
                    id="password" 
                    type="password" 
                    value={loginPassword}
                    onChange={(e) => setLoginPassword(e.target.value)}
                    required
                    disabled={isLoading}
                  />
                </div>
              </CardContent>
              <CardFooter>
                <Button className="w-full" type="submit" disabled={isLoading}>
                  {isLoading && (
                    <span className="mr-2 animate-spin">⚪</span>
                  )}
                  Sign In
                </Button>
              </CardFooter>
            </form>
          </Card>
        </TabsContent>
        <TabsContent value="register">
          <Card>
            <form onSubmit={handleRegister}>
              <CardHeader>
                <CardTitle>Register</CardTitle>
                <CardDescription>
                  Create a new account and start improving.
                </CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="space-y-1">
                  <Label htmlFor="name">Name</Label>
                  <Input 
                    id="name" 
                    placeholder="Magnus Carlsen" 
                    value={registerName}
                    onChange={(e) => setRegisterName(e.target.value)}
                    required
                    disabled={isLoading}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="new-email">Email</Label>
                  <Input 
                    id="new-email" 
                    type="email" 
                    placeholder="m@example.com" 
                    value={registerEmail}
                    onChange={(e) => setRegisterEmail(e.target.value)}
                    required
                    disabled={isLoading}
                  />
                </div>
                <div className="space-y-1">
                  <Label htmlFor="new-password">Password</Label>
                  <Input 
                    id="new-password" 
                    type="password" 
                    value={registerPassword}
                    onChange={(e) => setRegisterPassword(e.target.value)}
                    required
                    disabled={isLoading}
                  />
                </div>
              </CardContent>
              <CardFooter>
                <Button className="w-full" type="submit" disabled={isLoading}>
                  {isLoading && (
                    <span className="mr-2 animate-spin">⚪</span>
                  )}
                  Create account
                </Button>
              </CardFooter>
            </form>
          </Card>
        </TabsContent>
      </Tabs>
      <div className="relative">
        <div className="absolute inset-0 flex items-center">
          <span className="w-full border-t" />
        </div>
        <div className="relative flex justify-center text-xs uppercase">
          <span className="bg-background px-2 text-muted-foreground">
            Or continue with
          </span>
        </div>
      </div>
      <Button variant="outline" type="button" disabled={isLoading} onClick={() => signIn('google')}>
        {isLoading ? (
           <span className="mr-2 animate-spin">⚪</span>
        ) : (
          <span className="mr-2">G</span>
        )}{" "}
        Google
      </Button>
    </div>
  )
}
