'use client'

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts'
import { format, differenceInDays } from 'date-fns'
import type { ValueType } from 'recharts/types/component/DefaultTooltipContent'

interface MetricPoint {
  bucket: string
  value: number
}

interface MetricSeriesChartProps {
  data: MetricPoint[]
  startDate: Date
  endDate: Date
  color?: string
}

export function MetricSeriesChart({
  data,
  startDate,
  endDate,
  color = '#2563eb',
}: MetricSeriesChartProps) {
  // Determine if delta > 30 days
  const isLargeDelta = differenceInDays(endDate, startDate) > 30

  // Format the X axis tick depending on the date range
  const formatXAxis = (tickItem: string) => {
    const date = new Date(tickItem)
    if (isLargeDelta) {
      // Delta > 30 days: DD MMM
      return format(date, 'dd MMM')
    } else {
      // Delta <= 30 days: HH:mm
      return format(date, 'HH:mm')
    }
  }

  // Format the Tooltip
  const formatTooltip = (value: any): [string, string] => {
    if (value === undefined || value === null) return ['', 'Value']
    const numericValue =
      typeof value === 'number' ? value : Number.parseFloat(String(value))
    return [numericValue.toFixed(2), 'Value']
  }
  
  const formatLabel = (label: any): string => {
    if (!label) return ''
    try {
      const date = new Date(label)
      return format(date, 'yyyy-MM-dd HH:mm')
    } catch {
      return String(label)
    }
  }

  return (
    <div className="w-full h-80">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart
          data={data}
          margin={{
            top: 10,
            right: 30,
            left: 0,
            bottom: 0,
          }}
        >
          <CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#e5e7eb" />
          <XAxis 
            dataKey="bucket" 
            tickFormatter={formatXAxis} 
            stroke="#6b7280"
            fontSize={12}
            tickMargin={10}
            minTickGap={30}
          />
          <YAxis 
            stroke="#6b7280" 
            fontSize={12} 
            tickFormatter={(value) => Number(value).toFixed(1)} 
            width={40}
          />
          <Tooltip 
            formatter={formatTooltip}
            labelFormatter={formatLabel}
            contentStyle={{ borderRadius: '8px', border: 'none', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }}
          />
          <Line
            type="monotone"
            dataKey="value"
            stroke={color}
            strokeWidth={2}
            dot={false}
            activeDot={{ r: 6 }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
