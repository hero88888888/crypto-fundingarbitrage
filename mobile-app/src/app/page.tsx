'use client'

import { useEffect } from 'react'
import { useRouter } from 'next/navigation'
import { useAuthStore } from '@/lib/stores/auth'
import { Dashboard } from '@/components/dashboard/dashboard'
import { LoginScreen } from '@/components/auth/login-screen'

export default function Home() {
  const { isAuthenticated } = useAuthStore()
  const router = useRouter()

  useEffect(() => {
    // Check if app is installed as PWA
    if (window.matchMedia('(display-mode: standalone)').matches) {
      console.log('Running as PWA')
    }
  }, [])

  if (!isAuthenticated) {
    return <LoginScreen />
  }

  return <Dashboard />
}
