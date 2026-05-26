'use client'

import Sidebar from '@/components/dashboard/Sidebar'

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode
}) {
  return (
    <div className="flex bg-[#F8FAFC] min-h-screen text-slate-800 font-sans">
      {/* Fixed left sidebar */}
      <Sidebar />

      {/* Main content wrapper */}
      <div className="flex-1 pl-64 min-h-screen overflow-x-hidden flex flex-col">
        {children}
      </div>
    </div>
  )
}
