"use client"

import { useState, useEffect } from "react"
import { AuthForm } from "@/components/AuthForm"

const QUOTES = [
  {
    text: "Chess, like love, like music, has the power to make men happy.",
    author: "Siegbert Tarrasch"
  },
  {
    text: "The hardest game to win is a won game.",
    author: "Emanuel Lasker"
  },
  {
    text: "I don't believe in psychology. I believe in good moves.",
    author: "Bobby Fischer"
  },
  {
    text: "You may learn much more from a game you lose than from a game you win.",
    author: "José Raúl Capablanca"
  }
]

export default function AuthPage() {
  const [quoteIndex, setQuoteIndex] = useState(0)

  useEffect(() => {
    const interval = setInterval(() => {
      setQuoteIndex((prev) => (prev + 1) % QUOTES.length)
    }, 8000)
    return () => clearInterval(interval)
  }, [])

  return (
    <div className="flex min-h-screen">
      {/* Left side - Auth Form */}
      <div className="flex w-full flex-col justify-center px-4 sm:px-12 md:w-1/2 lg:px-24">
        <div className="mx-auto flex w-full max-w-sm flex-col items-center">
          <AuthForm />
        </div>
      </div>

      {/* Right side - Hero / Quotes */}
      <div className="hidden w-1/2 flex-col justify-center bg-background p-12 text-foreground md:flex relative overflow-hidden border-l border-border">
        {/* Subtle patterned background */}
        <div className="absolute inset-0 bg-[url('https://www.transparenttextures.com/patterns/carbon-fibre.png')] opacity-10 dark:opacity-20"></div>
        <div className="absolute inset-0 bg-gradient-to-br from-primary/20 to-secondary/10 dark:from-primary/30 dark:to-secondary/20"></div>
        
        <div className="relative z-10 mx-auto max-w-lg space-y-6 text-center">
          <div className="transition-opacity duration-1000 ease-in-out">
            <h2 className="text-3xl font-serif italic mb-4 leading-relaxed text-foreground">
              &ldquo;{QUOTES[quoteIndex].text}&rdquo;
            </h2>
            <p className="text-lg font-medium text-primary">
              — {QUOTES[quoteIndex].author}
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}
