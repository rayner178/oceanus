'use client'

import React from 'react'

export default function SkeletonCard() {
  return (
    <div className="bg-white p-6 rounded-[12px] shadow-[0_1px_3px_rgba(0,0,0,0.04)] border border-gray-100 animate-pulse flex flex-col justify-between h-[140px]">
      <div className="flex justify-between items-start">
        <div className="h-4 bg-gray-200 rounded w-28"></div>
        <div className="w-10 h-10 bg-gray-200 rounded-lg"></div>
      </div>
      <div className="space-y-2.5 mt-4">
        <div className="h-8 bg-gray-200 rounded w-24"></div>
        <div className="h-3.5 bg-gray-100 rounded w-36"></div>
      </div>
    </div>
  )
}
