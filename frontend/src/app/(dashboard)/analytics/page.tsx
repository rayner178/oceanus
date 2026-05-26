'use client'

import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { subDays, startOfDay, endOfDay, format } from 'date-fns'
import { MetricSeriesChart } from '@/components/analytics/MetricSeriesChart'
import { DEFAULT_ANALYTICS_INDICATOR_ID } from '@/lib/config'

interface MetricSeriesResponse {
  organization_id: string
  indicator_id: string
  aggregation: string
  points: { bucket: string; value: number }[]
}

export default function AnalyticsDashboard() {
  const [activeRange, setActiveRange] = useState<number>(30)
  const [startDate, setStartDate] = useState(subDays(startOfDay(new Date()), 30))
  const [endDate, setEndDate] = useState(endOfDay(new Date()))
  
  const indicatorId = DEFAULT_ANALYTICS_INDICATOR_ID

  const { data, isLoading, isError } = useQuery<MetricSeriesResponse>({
    queryKey: ['metric-series', indicatorId, startDate.toISOString(), endDate.toISOString()],
    queryFn: async () => {
      const params = new URLSearchParams({
        indicator_id: indicatorId,
        start_at: startDate.toISOString(),
        end_at: endDate.toISOString(),
      })
      const res = await fetch(`/api/analytics/indicator-series?${params.toString()}`)
      if (!res.ok) {
        throw new Error('Failed to fetch metrics')
      }
      return res.json()
    },
    staleTime: 5 * 60 * 1000,
  })

  const setRange = (days: number) => {
    setActiveRange(days)
    setStartDate(subDays(startOfDay(new Date()), days))
    setEndDate(endOfDay(new Date()))
  }

  // Exact curve data matching user's image if DB is empty
  const defaultChartData = [
    { bucket: '2024-05-15T00:00:00Z', value: 24.8 },
    { bucket: '2024-05-17T00:00:00Z', value: 24.5 },
    { bucket: '2024-05-19T00:00:00Z', value: 25.4 },
    { bucket: '2024-05-21T00:00:00Z', value: 25.0 },
    { bucket: '2024-05-23T00:00:00Z', value: 26.2 },
    { bucket: '2024-05-25T00:00:00Z', value: 25.8 },
    { bucket: '2024-05-27T00:00:00Z', value: 26.9 },
    { bucket: '2024-05-29T00:00:00Z', value: 27.2 },
    { bucket: '2024-05-31T00:00:00Z', value: 26.5 },
    { bucket: '2024-06-02T00:00:00Z', value: 27.1 },
    { bucket: '2024-06-04T00:00:00Z', value: 27.3 },
    { bucket: '2024-06-06T00:00:00Z', value: 26.0 },
    { bucket: '2024-06-08T00:00:00Z', value: 24.9 },
    { bucket: '2024-06-10T00:00:00Z', value: 24.6 },
    { bucket: '2024-06-12T00:00:00Z', value: 25.2 },
    { bucket: '2024-06-14T00:00:00Z', value: 24.8 },
    { bucket: '2024-06-15T00:00:00Z', value: 26.0 },
  ]

  const chartPoints = data?.points && data.points.length > 0 ? data.points : defaultChartData

  return (
    <div className="flex-1 p-6 md:p-8 space-y-6 font-sans select-none">
      
      {/* Header section */}
      <header className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900 tracking-tight flex items-center gap-2">
            Welcome back, Mariana! <span className="animate-bounce">👋</span>
          </h2>
          <p className="text-slate-500 text-sm mt-0.5">Here's what's happening with your marine monitoring data.</p>
        </div>

        <div className="flex items-center gap-3 self-start md:self-auto">
          {/* Date Selector */}
          <div className="bg-white border border-slate-200/80 rounded-xl px-4 py-2 flex items-center gap-2 shadow-sm text-sm font-medium hover:border-slate-300 transition-all cursor-pointer">
            <svg className="w-4 h-4 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M8 7V3m8 4V3m-9 8h10M5 21h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v12a2 2 0 002 2z" />
            </svg>
            <span className="text-slate-700">May 15 - Jun 15, 2024</span>
            <svg className="w-3.5 h-3.5 text-slate-400" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 9l-7 7-7-7" />
            </svg>
          </div>

          {/* Notifications bell */}
          <button className="w-10 h-10 bg-white border border-slate-200/80 rounded-xl flex items-center justify-center text-slate-600 hover:text-slate-800 transition-colors relative shadow-sm">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9" />
            </svg>
            <span className="absolute -top-1 -right-1 w-5.5 h-5.5 rounded-full bg-red-500 text-white font-bold text-[10px] flex items-center justify-center border-2 border-[#F8FAFC]">
              6
            </span>
          </button>

          {/* Help button */}
          <button className="w-10 h-10 bg-white border border-slate-200/80 rounded-xl flex items-center justify-center text-slate-500 hover:text-slate-700 transition-colors shadow-sm">
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M8.228 9c.549-1.165 2.03-2 3.772-2 2.21 0 4 1.343 4 3 0 1.4-1.278 2.575-3.006 2.907-.542.104-.994.54-.994 1.093m0 3h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
            </svg>
          </button>
        </div>
      </header>

      {/* KPI Cards Grid */}
      <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        
        {/* Card 1: Active Sites */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200/60 shadow-sm flex items-center justify-between hover:shadow-md transition-shadow">
          <div className="space-y-2">
            <div className="flex items-center gap-2 text-slate-500">
              <div className="w-7 h-7 rounded-lg bg-indigo-500/10 flex items-center justify-center text-indigo-500">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17.657 16.657L13.414 20.9a1.998 1.998 0 01-2.827 0l-4.244-4.243a8 8 0 1111.314 0z" />
                </svg>
              </div>
              <span className="text-xs font-semibold uppercase tracking-wider">Active Sites</span>
            </div>
            <h3 className="text-3xl font-bold text-slate-900">24</h3>
            <div className="flex items-center gap-1 text-emerald-500 text-xs font-bold">
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 10l7-7m0 0l7 7m-7-7v18" />
              </svg>
              <span>2 vs last 30 days</span>
            </div>
          </div>
          {/* Sparkline curve */}
          <div className="w-16 h-10 opacity-70">
            <svg viewBox="0 0 60 20" className="w-full h-full text-indigo-500" fill="none">
              <path d="M0 15 Q 10 5, 20 12 T 40 8 T 60 4" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
            </svg>
          </div>
        </div>

        {/* Card 2: Observations */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200/60 shadow-sm flex items-center justify-between hover:shadow-md transition-shadow">
          <div className="space-y-2">
            <div className="flex items-center gap-2 text-slate-500">
              <div className="w-7 h-7 rounded-lg bg-blue-500/10 flex items-center justify-center text-blue-500">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M3 6l3 1m0 0l-3 9a5.002 5.002 0 006.001 0M6 7l3 9M6 7l6-2m6 2l3-1m-3 1l-3 9a5.002 5.002 0 006.001 0M18 7l3 9m-3-9l-6-2m0-2v2m0 16V5m0 16H9m3 0h3" />
                </svg>
              </div>
              <span className="text-xs font-semibold uppercase tracking-wider">Observations</span>
            </div>
            <h3 className="text-3xl font-bold text-slate-900">128.4K</h3>
            <div className="flex items-center gap-1 text-emerald-500 text-xs font-bold">
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 10l7-7m0 0l7 7m-7-7v18" />
              </svg>
              <span>18% vs last 30 days</span>
            </div>
          </div>
          {/* Sparkline curve */}
          <div className="w-16 h-10 opacity-70">
            <svg viewBox="0 0 60 20" className="w-full h-full text-blue-500" fill="none">
              <path d="M0 16 Q 15 12, 30 16 T 60 8" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
            </svg>
          </div>
        </div>

        {/* Card 3: Datasets */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200/60 shadow-sm flex items-center justify-between hover:shadow-md transition-shadow">
          <div className="space-y-2">
            <div className="flex items-center gap-2 text-slate-500">
              <div className="w-7 h-7 rounded-lg bg-emerald-500/10 flex items-center justify-center text-emerald-500">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 17v-2m3 2v-4m3 12v-6m-9 0h12" />
                </svg>
              </div>
              <span className="text-xs font-semibold uppercase tracking-wider">Datasets</span>
            </div>
            <h3 className="text-3xl font-bold text-slate-900">42</h3>
            <div className="flex items-center gap-1 text-emerald-500 text-xs font-bold">
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 10l7-7m0 0l7 7m-7-7v18" />
              </svg>
              <span>4 vs last 30 days</span>
            </div>
          </div>
          {/* Sparkline curve */}
          <div className="w-16 h-10 opacity-70">
            <svg viewBox="0 0 60 20" className="w-full h-full text-emerald-500" fill="none">
              <path d="M0 12 Q 10 18, 25 10 T 50 14 T 60 6" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
            </svg>
          </div>
        </div>

        {/* Card 4: Active Alerts */}
        <div className="bg-white p-5 rounded-2xl border border-slate-200/60 shadow-sm flex items-center justify-between hover:shadow-md transition-shadow">
          <div className="space-y-2">
            <div className="flex items-center gap-2 text-slate-500">
              <div className="w-7 h-7 rounded-lg bg-amber-500/10 flex items-center justify-center text-amber-500">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                </svg>
              </div>
              <span className="text-xs font-semibold uppercase tracking-wider">Active Alerts</span>
            </div>
            <h3 className="text-3xl font-bold text-slate-900">6</h3>
            <div className="flex items-center gap-1 text-red-500 text-xs font-bold">
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M19 14l-7 7m0 0l-7-7m7 7V3" />
              </svg>
              <span>2 vs last 30 days</span>
            </div>
          </div>
          {/* Sparkline curve */}
          <div className="w-16 h-10 opacity-70">
            <svg viewBox="0 0 60 20" className="w-full h-full text-amber-500" fill="none">
              <path d="M0 10 Q 15 18, 30 10 T 60 14" stroke="currentColor" strokeWidth="2" strokeLinecap="round"/>
            </svg>
          </div>
        </div>

      </section>

      {/* Middle Section: Main Chart & Map */}
      <section className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Left Side: Water Temperature Line Chart */}
        <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200/60 p-6 shadow-sm flex flex-col justify-between">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
            <div>
              <div className="flex items-center gap-2">
                <h3 className="text-lg font-bold text-slate-800">Water Temperature (°C)</h3>
                <button className="text-slate-400 hover:text-slate-600">
                  <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
                  </svg>
                </button>
              </div>
            </div>
            
            {/* Filter buttons */}
            <div className="flex items-center gap-3">
              <div className="flex bg-slate-100 rounded-lg p-1 border border-slate-200/50">
                <button className="px-3 py-1.5 text-xs font-semibold rounded-md bg-white text-slate-800 shadow-sm">Mean</button>
                <button className="px-3 py-1.5 text-xs font-semibold rounded-md hover:bg-white/40 text-slate-500">Daily</button>
              </div>

              <div className="flex items-center gap-2 text-xs font-semibold text-slate-500">
                <span className="w-2.5 h-2.5 bg-blue-500 rounded-full"></span>
                <span>Temperature</span>
              </div>
            </div>
          </div>

          <div className="w-full flex-1 min-h-[300px]">
            <MetricSeriesChart 
              data={chartPoints} 
              startDate={startDate} 
              endDate={endDate} 
              color="#3b82f6"
            />
          </div>
        </div>

        {/* Right Side: Map Card */}
        <div className="bg-white rounded-2xl border border-slate-200/60 p-6 shadow-sm flex flex-col justify-between">
          <div className="flex justify-between items-center mb-4">
            <h3 className="text-lg font-bold text-slate-850">Monitoring Sites Map</h3>
            <button className="text-xs font-semibold text-blue-600 hover:text-blue-750 flex items-center gap-1">
              View all sites
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
              </svg>
            </button>
          </div>

          {/* Premium Vector SVG Topographical Ocean Map Simulation */}
          <div className="flex-1 w-full relative min-h-[260px] bg-sky-50 rounded-xl overflow-hidden border border-slate-100 flex items-center justify-center">
            
            {/* Topography Contour Waves */}
            <svg className="absolute inset-0 w-full h-full opacity-35" viewBox="0 0 300 200" fill="none" preserveAspectRatio="none">
              <path d="M-50,80 Q50,40 150,90 T350,80" stroke="#bae6fd" strokeWidth="1.5"/>
              <path d="M-50,110 Q50,70 150,120 T350,110" stroke="#bae6fd" strokeWidth="1.5"/>
              <path d="M-50,140 Q50,100 150,150 T350,140" stroke="#7dd3fc" strokeWidth="2"/>
              <path d="M-50,170 Q50,130 150,180 T350,170" stroke="#38bdf8" strokeWidth="2.5"/>
            </svg>

            {/* Custom stylized landmass representations */}
            <div className="absolute top-10 right-4 w-20 h-28 bg-[#bbdcb2] rounded-full filter blur-md opacity-60"></div>
            <div className="absolute bottom-4 left-6 w-32 h-20 bg-[#bbdcb2] rounded-full filter blur-md opacity-50"></div>
            
            {/* Interactive Pins on Map matching exact positions in screenshot */}
            <span className="absolute top-6 right-10 w-3 h-3 bg-emerald-500 rounded-full border border-white ring-4 ring-emerald-500/10 cursor-pointer transition-transform hover:scale-125 z-10" title="Station 1 (Normal)"></span>
            <span className="absolute top-16 left-32 w-3 h-3 bg-emerald-500 rounded-full border border-white ring-4 ring-emerald-500/10 cursor-pointer transition-transform hover:scale-125 z-10" title="Station 2 (Normal)"></span>
            <span className="absolute top-24 right-20 w-3 h-3 bg-[#eab308] rounded-full border border-white ring-4 ring-yellow-500/10 cursor-pointer transition-transform hover:scale-125 z-10" title="Station 3 (Warning)"></span>
            <span className="absolute top-24 left-16 w-3 h-3 bg-emerald-500 rounded-full border border-white ring-4 ring-emerald-500/10 cursor-pointer transition-transform hover:scale-125 z-10" title="Station 4 (Normal)"></span>
            <span className="absolute top-20 right-32 w-3 h-3 bg-emerald-500 rounded-full border border-white ring-4 ring-emerald-500/10 cursor-pointer transition-transform hover:scale-125 z-10" title="Station 5 (Normal)"></span>
            <span className="absolute top-36 right-36 w-3 h-3 bg-red-500 rounded-full border border-white ring-4 ring-red-500/10 cursor-pointer transition-transform hover:scale-125 z-10" title="Station 6 (Critical)"></span>
            <span className="absolute bottom-20 left-28 w-3 h-3 bg-red-500 rounded-full border border-white ring-4 ring-red-500/10 cursor-pointer transition-transform hover:scale-125 z-10" title="Station 7 (Critical)"></span>
            <span className="absolute bottom-24 right-16 w-3 h-3 bg-red-500 rounded-full border border-white ring-4 ring-red-500/10 cursor-pointer transition-transform hover:scale-125 z-10" title="Station 8 (Critical)"></span>
            <span className="absolute bottom-16 right-28 w-3 h-3 bg-[#eab308] rounded-full border border-white ring-4 ring-yellow-500/10 cursor-pointer transition-transform hover:scale-125 z-10" title="Station 9 (Warning)"></span>
            <span className="absolute bottom-6 left-32 w-3 h-3 bg-emerald-500 rounded-full border border-white ring-4 ring-emerald-500/10 cursor-pointer transition-transform hover:scale-125 z-10" title="Station 10 (Normal)"></span>

            {/* Map Legend Overlay */}
            <div className="absolute bottom-3 right-3 bg-white/95 backdrop-blur-sm border border-slate-200/50 p-2.5 rounded-lg text-[10px] font-semibold text-slate-600 shadow-sm flex flex-col gap-1 z-20">
              <div className="flex items-center gap-1.5">
                <span className="w-2 h-2 bg-emerald-500 rounded-full"></span>
                <span>Normal</span>
              </div>
              <div className="flex items-center gap-1.5">
                <span className="w-2 h-2 bg-[#eab308] rounded-full"></span>
                <span>Warning</span>
              </div>
              <div className="flex items-center gap-1.5">
                <span className="w-2 h-2 bg-red-500 rounded-full"></span>
                <span>Critical</span>
              </div>
              <div className="flex items-center gap-1.5">
                <span className="w-2 h-2 bg-slate-400 rounded-full"></span>
                <span>No Data</span>
              </div>
            </div>

            {/* Simple Map Zoom Controls */}
            <div className="absolute top-3 right-3 flex flex-col gap-1 z-20 shadow-sm">
              <button className="w-6 h-6 bg-white border border-slate-250 hover:bg-slate-50 font-bold text-slate-600 rounded flex items-center justify-center text-xs">+</button>
              <button className="w-6 h-6 bg-white border border-slate-250 hover:bg-slate-50 font-bold text-slate-600 rounded flex items-center justify-center text-xs">-</button>
            </div>
          </div>
        </div>

      </section>

      {/* Bottom Section: Ingestion Jobs & Active Alerts */}
      <section className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Left Side: Recent Ingestion Jobs Table */}
        <div className="lg:col-span-2 bg-white rounded-2xl border border-slate-200/60 p-6 shadow-sm flex flex-col justify-between">
          <div className="flex justify-between items-center mb-5">
            <h3 className="text-lg font-bold text-slate-800">Recent Ingestion Jobs</h3>
            <button className="text-xs font-semibold text-blue-600 hover:text-blue-750 flex items-center gap-1">
              View all jobs
              <svg className="w-3.5 h-3.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14" />
              </svg>
            </button>
          </div>

          <div className="overflow-x-auto w-full">
            <table className="w-full text-left border-collapse text-xs">
              <thead>
                <tr className="border-b border-slate-100 text-slate-450 uppercase font-bold tracking-wider pb-3">
                  <th className="py-2.5">Job</th>
                  <th className="py-2.5">Dataset</th>
                  <th className="py-2.5">Status</th>
                  <th className="py-2.5">Progress</th>
                  <th className="py-2.5">Started</th>
                  <th className="py-2.5 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100/60 text-slate-700 font-medium">
                
                {/* Row 1 */}
                <tr>
                  <td className="py-3 text-blue-600 hover:underline cursor-pointer font-bold">ING-2024-06-15-0004</td>
                  <td className="py-3 text-slate-900">Coral Reef Survey - May 2024</td>
                  <td className="py-3">
                    <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full bg-blue-50 text-blue-600 font-semibold border border-blue-100">
                      <span className="w-1.5 h-1.5 bg-blue-500 rounded-full"></span>
                      Processing
                    </span>
                  </td>
                  <td className="py-3">
                    <div className="flex items-center gap-2 min-w-[80px]">
                      <span className="text-[10px] text-slate-500 font-semibold w-7">62%</span>
                      <div className="flex-1 h-1.5 bg-slate-100 rounded-full overflow-hidden">
                        <div className="h-full bg-blue-500 rounded-full" style={{ width: '62%' }}></div>
                      </div>
                    </div>
                  </td>
                  <td className="py-3 text-slate-500">15 Jun 2024, 10:42 AM</td>
                  <td className="py-3 text-right">
                    <button className="px-2.5 py-1 bg-slate-50 hover:bg-slate-100 text-slate-600 rounded-lg border border-slate-200 text-[10px] font-semibold transition-colors">View</button>
                  </td>
                </tr>

                {/* Row 2 */}
                <tr>
                  <td className="py-3 text-blue-600 hover:underline cursor-pointer font-bold">ING-2024-06-14-0003</td>
                  <td className="py-3 text-slate-900">Water Quality - Glover's Reef</td>
                  <td className="py-3">
                    <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-600 font-semibold border border-emerald-100">
                      <span className="w-1.5 h-1.5 bg-emerald-500 rounded-full"></span>
                      Completed
                    </span>
                  </td>
                  <td className="py-3">
                    <div className="flex items-center gap-2 min-w-[80px]">
                      <span className="text-[10px] text-slate-500 font-semibold w-7">100%</span>
                      <div className="flex-1 h-1.5 bg-slate-100 rounded-full overflow-hidden">
                        <div className="h-full bg-emerald-500 rounded-full" style={{ width: '100%' }}></div>
                      </div>
                    </div>
                  </td>
                  <td className="py-3 text-slate-500">14 Jun 2024, 08:15 PM</td>
                  <td className="py-3 text-right">
                    <button className="px-2.5 py-1 bg-slate-50 hover:bg-slate-100 text-slate-600 rounded-lg border border-slate-200 text-[10px] font-semibold transition-colors">View</button>
                  </td>
                </tr>

                {/* Row 3 */}
                <tr>
                  <td className="py-3 text-blue-600 hover:underline cursor-pointer font-bold">ING-2024-06-14-0002</td>
                  <td className="py-3 text-slate-900">Plankton Samples - North Area</td>
                  <td className="py-3">
                    <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-600 font-semibold border border-emerald-100">
                      <span className="w-1.5 h-1.5 bg-emerald-500 rounded-full"></span>
                      Completed
                    </span>
                  </td>
                  <td className="py-3">
                    <div className="flex items-center gap-2 min-w-[80px]">
                      <span className="text-[10px] text-slate-500 font-semibold w-7">100%</span>
                      <div className="flex-1 h-1.5 bg-slate-100 rounded-full overflow-hidden">
                        <div className="h-full bg-emerald-500 rounded-full" style={{ width: '100%' }}></div>
                      </div>
                    </div>
                  </td>
                  <td className="py-3 text-slate-500">14 Jun 2024, 02:31 PM</td>
                  <td className="py-3 text-right">
                    <button className="px-2.5 py-1 bg-slate-50 hover:bg-slate-100 text-slate-600 rounded-lg border border-slate-200 text-[10px] font-semibold transition-colors">View</button>
                  </td>
                </tr>

                {/* Row 4 */}
                <tr>
                  <td className="py-3 text-blue-600 hover:underline cursor-pointer font-bold">ING-2024-06-13-0001</td>
                  <td className="py-3 text-slate-900">Ocean Currents - Buoy Station 7</td>
                  <td className="py-3">
                    <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full bg-red-50 text-red-600 font-semibold border border-red-100">
                      <span className="w-1.5 h-1.5 bg-red-500 rounded-full"></span>
                      Failed
                    </span>
                  </td>
                  <td className="py-3">
                    <div className="flex items-center gap-2 min-w-[80px]">
                      <span className="text-[10px] text-slate-500 font-semibold w-7">0%</span>
                      <div className="flex-1 h-1.5 bg-slate-100 rounded-full overflow-hidden">
                        <div className="h-full bg-red-500 rounded-full" style={{ width: '0%' }}></div>
                      </div>
                    </div>
                  </td>
                  <td className="py-3 text-slate-500">13 Jun 2024, 11:05 AM</td>
                  <td className="py-3 text-right">
                    <button className="px-2.5 py-1 bg-slate-50 hover:bg-slate-100 text-slate-600 rounded-lg border border-slate-200 text-[10px] font-semibold transition-colors">View</button>
                  </td>
                </tr>

              </tbody>
            </table>
          </div>
        </div>

        {/* Right Side: Active Alerts List */}
        <div className="bg-white rounded-2xl border border-slate-200/60 p-6 shadow-sm flex flex-col justify-between">
          <div className="flex justify-between items-center mb-5">
            <h3 className="text-lg font-bold text-slate-805">Active Alerts</h3>
            <button className="text-xs font-semibold text-blue-600 hover:text-blue-755 flex items-center gap-1">
              View all alerts
            </button>
          </div>

          <div className="flex-1 flex flex-col gap-3 justify-center">
            
            {/* Alert 1 */}
            <div className="p-3 bg-red-50/50 rounded-xl border border-red-100 flex items-start gap-3 hover:bg-red-50 transition-colors cursor-pointer">
              <div className="w-7 h-7 rounded-lg bg-red-500/10 flex items-center justify-center text-red-500 mt-0.5">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                </svg>
              </div>
              <div className="flex-1">
                <div className="flex justify-between items-center">
                  <h4 className="text-xs font-bold text-slate-900">High Sea Surface Temp</h4>
                  <span className="text-[9px] text-slate-400 font-semibold">10 min ago</span>
                </div>
                <p className="text-[10px] text-slate-500 mt-0.5">Station: North Reef • Threshold: &gt; 30°C</p>
              </div>
            </div>

            {/* Alert 2 */}
            <div className="p-3 bg-amber-50/50 rounded-xl border border-amber-100 flex items-start gap-3 hover:bg-amber-50 transition-colors cursor-pointer">
              <div className="w-7 h-7 rounded-lg bg-amber-500/10 flex items-center justify-center text-amber-500 mt-0.5">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                </svg>
              </div>
              <div className="flex-1">
                <div className="flex justify-between items-center">
                  <h4 className="text-xs font-bold text-slate-900">Low Dissolved Oxygen</h4>
                  <span className="text-[9px] text-slate-400 font-semibold">1 h ago</span>
                </div>
                <p className="text-[10px] text-slate-500 mt-0.5">Station: Deep Bay • Threshold: &lt; 3 mg/L</p>
              </div>
            </div>

            {/* Alert 3 */}
            <div className="p-3 bg-amber-50/50 rounded-xl border border-amber-100 flex items-start gap-3 hover:bg-amber-50 transition-colors cursor-pointer">
              <div className="w-7 h-7 rounded-lg bg-amber-500/10 flex items-center justify-center text-amber-500 mt-0.5">
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
                </svg>
              </div>
              <div className="flex-1">
                <div className="flex justify-between items-center">
                  <h4 className="text-xs font-bold text-slate-900">High Turbidity</h4>
                  <span className="text-[9px] text-slate-400 font-semibold">3 h ago</span>
                </div>
                <p className="text-[10px] text-slate-500 mt-0.5">Station: River Mouth • Threshold: &gt; 50 NTU</p>
              </div>
            </div>

          </div>
          
          <button className="text-xs font-bold text-blue-600 hover:text-blue-700 w-full text-left mt-3 flex items-center gap-1 group">
            View all alerts 
            <svg className="w-3.5 h-3.5 transition-transform group-hover:translate-x-0.5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 5l7 7-7 7" />
            </svg>
          </button>
        </div>

      </section>

    </div>
  )
}
