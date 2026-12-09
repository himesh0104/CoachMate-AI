"use client"

import * as React from "react"
import { Moon, Sun } from "lucide-react"
import { useTheme } from "next-themes"

import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu"

export function ThemeToggle() {
  const { setTheme, resolvedTheme } = useTheme()
  const [mounted, setMounted] = React.useState(false)

  React.useEffect(() => {
    setMounted(true)
  }, [])

  return (
    <DropdownMenu>
      <DropdownMenuTrigger className="flex items-center w-full justify-start px-4 py-3 rounded-xl border-none shadow-none text-muted-foreground hover:bg-accent hover:text-accent-foreground cursor-pointer transition-colors outline-none text-sm font-medium">
        <div className="relative flex items-center">
          {mounted && resolvedTheme === "dark" ? (
            <Moon className="h-5 w-5 mr-3 text-muted-foreground" />
          ) : (
            <Sun className="h-5 w-5 mr-3 text-muted-foreground" />
          )}
          <span>Theme</span>
        </div>
      </DropdownMenuTrigger>
      <DropdownMenuContent align="end">
        <DropdownMenuItem onClick={() => setTheme("light")}>
          Light
        </DropdownMenuItem>
        <DropdownMenuItem onClick={() => setTheme("dark")}>
          Dark
        </DropdownMenuItem>
        <DropdownMenuItem onClick={() => setTheme("system")}>
          System
        </DropdownMenuItem>
      </DropdownMenuContent>
    </DropdownMenu>
  )
}
