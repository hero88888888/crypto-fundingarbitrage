'use client'

import { useState, useEffect } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { HomeView } from './views/home-view'
import { PositionsView } from './views/positions-view'
import { OpportunitiesView } from './views/opportunities-view'
import { PerformanceView } from './views/performance-view'
import { SettingsView } from './views/settings-view'
import { BottomNav } from './bottom-nav'
import { Header } from './header'
import { useMetrics } from '@/hooks/use-metrics'
import { useWebSocket } from '@/hooks/use-websocket'

export function Dashboard() {
  const [activeTab, setActiveTab] = useState('home')
  const { metrics, isLoading: metricsLoading } = useMetrics()
  const { connect, disconnect } = useWebSocket()

  useEffect(() => {
    // Connect to WebSocket for real-time updates
    connect()
    return () => disconnect()
  }, [connect, disconnect])

  return (
    <div className="flex flex-col h-screen bg-black">
      {/* Status Bar Safe Area */}
      <div className="safe-top bg-black" />
      
      {/* Header */}
      <Header metrics={metrics} />
      
      {/* Main Content */}
      <main className="flex-1 overflow-hidden">
        <Tabs value={activeTab} onValueChange={setActiveTab} className="h-full">
          <AnimatePresence mode="wait">
            <motion.div
              key={activeTab}
              initial={{ opacity: 0, x: 20 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -20 }}
              transition={{ duration: 0.2 }}
              className="h-full"
            >
              <TabsContent value="home" className="h-full m-0">
                <HomeView metrics={metrics} loading={metricsLoading} />
              </TabsContent>
              
              <TabsContent value="positions" className="h-full m-0">
                <PositionsView />
              </TabsContent>
              
              <TabsContent value="opportunities" className="h-full m-0">
                <OpportunitiesView />
              </TabsContent>
              
              <TabsContent value="performance" className="h-full m-0">
                <PerformanceView />
              </TabsContent>
              
              <TabsContent value="settings" className="h-full m-0">
                <SettingsView />
              </TabsContent>
            </motion.div>
          </AnimatePresence>
          
          {/* Bottom Navigation */}
          <BottomNav activeTab={activeTab} setActiveTab={setActiveTab} />
        </Tabs>
      </main>
    </div>
  )
}
