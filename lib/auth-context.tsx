"use client"

import React, { createContext, useContext, useState, useEffect } from "react"

interface AuthContextType {
  technicianEmail: string | null
  login: (email: string) => void
  logout: () => void
  isAuthenticated: boolean
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [technicianEmail, setTechnicianEmail] = useState<string | null>(null)
  const [isLoaded, setIsLoaded] = useState(false)

  useEffect(() => {
    // Load from session storage on mount
    const savedEmail = sessionStorage.getItem("technician_email")
    if (savedEmail) {
      setTechnicianEmail(savedEmail)
    }
    setIsLoaded(true)
  }, [])

  const login = (email: string) => {
    setTechnicianEmail(email)
    sessionStorage.setItem("technician_email", email)
  }

  const logout = () => {
    setTechnicianEmail(null)
    sessionStorage.removeItem("technician_email")
  }

  const isAuthenticated = !!technicianEmail

  if (!isLoaded) {
    return null // or a loading spinner
  }

  return (
    <AuthContext.Provider value={{ technicianEmail, login, logout, isAuthenticated }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider")
  }
  return context
}
