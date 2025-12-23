'use client'

import { Card } from '@/components/ui/card'
import { TrendingUp, TrendingDown, Activity, DollarSign } from 'lucide-react'
import { formatCurrency, formatPercent } from '@/lib/utils'
import { motion } from 'framer-motion'

interface HomeViewProps {
  metrics: any
  loading: boolean
}

export function HomeView({ metrics, loading }: HomeViewProps) {
  if (loading) {
    return (
      <div className="p-4 space-y-4">
        {[1, 2, 3, 4].map((i) => (
          <div key={i} className="h-24 bg-gray-900 rounded-xl animate-pulse" />
        ))}
      </div>
    )
  }

  const cards = [
    {
      title: 'Total Equity',
      value: formatCurrency(metrics?.current_equity || 0),
      change: formatPercent(metrics?.total_pnl_percent || 0),
      icon: DollarSign,
      color: metrics?.total_pnl_percent >= 0 ? 'text-green-500' : 'text-red-500',
      bgColor: metrics?.total_pnl_percent >= 0 ? 'bg-green-500/10' : 'bg-red-500/10',
    },
    {
      title: 'Today\'s P&L',
      value: formatCurrency(metrics?.daily_pnl || 0),
      change: formatPercent(metrics?.daily_pnl_percent || 0),
      icon: metrics?.daily_pnl >= 0 ? TrendingUp : TrendingDown,
      color: metrics?.daily_pnl >= 0 ? 'text-green-500' : 'text-red-500',
      bgColor: metrics?.daily_pnl >= 0 ? 'bg-green-500/10' : 'bg-red-500/10',
    },
    {
      title: 'Active Positions',
      value: metrics?.positions_count || 0,
      subtitle: `${formatCurrency(metrics?.total_exposure || 0)} exposure`,
      icon: Activity,
      color: 'text-blue-500',
      bgColor: 'bg-blue-500/10',
    },
    {
      title: 'Current Leverage',
      value: `${(metrics?.current_leverage || 0).toFixed(2)}x`,
      subtitle: `Max: ${(metrics?.max_leverage || 3).toFixed(1)}x`,
      icon: Activity,
      color: 'text-purple-500',
      bgColor: 'bg-purple-500/10',
    },
  ]

  return (
    <div className="p-4 space-y-4 pb-20">
      {/* Quick Stats */}
      <div className="grid grid-cols-2 gap-3">
        {cards.map((card, index) => (
          <motion.div
            key={card.title}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: index * 0.1 }}
          >
            <Card className="p-4 bg-gray-900 border-gray-800">
              <div className="flex items-start justify-between mb-2">
                <div className={`p-2 rounded-lg ${card.bgColor}`}>
                  <card.icon className={`h-4 w-4 ${card.color}`} />
                </div>
                {card.change && (
                  <span className={`text-xs font-medium ${card.color}`}>
                    {card.change}
                  </span>
                )}
              </div>
              <div>
                <p className="text-xs text-gray-400 mb-1">{card.title}</p>
                <p className="text-lg font-bold">{card.value}</p>
                {card.subtitle && (
                  <p className="text-xs text-gray-500 mt-1">{card.subtitle}</p>
                )}
              </div>
            </Card>
          </motion.div>
        ))}
      </div>

      {/* Performance Chart */}
      <Card className="p-4 bg-gray-900 border-gray-800">
        <h3 className="text-sm font-medium mb-4">Equity Curve</h3>
        <div className="h-48 flex items-center justify-center text-gray-600">
          {/* Add chart component here */}
          <p className="text-xs">Chart will be rendered here</p>
        </div>
      </Card>

      {/* Risk Metrics */}
      <Card className="p-4 bg-gray-900 border-gray-800">
        <h3 className="text-sm font-medium mb-4">Risk Metrics</h3>
        <div className="space-y-3">
          <div className="flex justify-between">
            <span className="text-xs text-gray-400">Sharpe Ratio</span>
            <span className="text-xs font-medium">
              {(metrics?.sharpe_ratio || 0).toFixed(2)}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-xs text-gray-400">Max Drawdown</span>
            <span className="text-xs font-medium">
              {formatPercent(metrics?.max_drawdown || 0)}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-xs text-gray-400">Win Rate</span>
            <span className="text-xs font-medium">
              {formatPercent(metrics?.win_rate || 0)}
            </span>
          </div>
        </div>
      </Card>
    </div>
  )
}
