'use client'

import { useCallback, useState } from 'react'
import { useDropzone } from 'react-dropzone'
import { useMutation, useQuery } from '@tanstack/react-query'

interface JobStatus {
  id: string
  status: 'pending' | 'processing' | 'completed' | 'failed'
  records_received: number
  records_persisted: number
  error_message?: string
}

export function IngestionUpload() {
  const [activeJobId, setActiveJobId] = useState<string | null>(null)
  const [code, setCode] = useState('DATASET-001')
  const [name, setName] = useState('Monthly Export')

  // Poll for job status if we have an activeJobId
  const { data: jobData } = useQuery<JobStatus>({
    queryKey: ['job-status', activeJobId],
    queryFn: async () => {
      if (!activeJobId) throw new Error('No active job')
      const res = await fetch(`/api/ingestion/jobs/${activeJobId}`)
      if (!res.ok) throw new Error('Failed to fetch job status')
      return res.json()
    },
    enabled: !!activeJobId,
    // Stop polling if completed or failed, else poll every 3s
    refetchInterval: (query) => {
      const status = query.state?.data?.status
      if (status === 'completed' || status === 'failed') return false
      return 3000
    },
  })

  const uploadMutation = useMutation({
    mutationFn: async (file: File) => {
      const formData = new FormData()
      formData.append('file', file)
      formData.append('code', code)
      formData.append('name', name)
      // Hardcoded defaults for demo purposes
      formData.append('source_type', 'file_upload')

      const res = await fetch('/api/ingestion/upload', {
        method: 'POST',
        body: formData,
      })

      if (!res.ok) {
        const errorData = await res.json()
        throw new Error(errorData.error || 'Upload failed')
      }

      return res.json()
    },
    onSuccess: (data) => {
      // API returns DatasetSubmissionResponse: { dataset: {...}, job: {...}, issues: [...] }
      if (data.job?.id) {
        setActiveJobId(data.job.id)
      }
    },
  })

  const onDrop = useCallback(
    (acceptedFiles: File[]) => {
      if (acceptedFiles.length > 0) {
        uploadMutation.mutate(acceptedFiles[0])
      }
    },
    [uploadMutation]
  )

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    maxFiles: 1,
    accept: {
      'text/csv': ['.csv'],
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'],
    },
  })

  // Calculate real progress
  let progress = 0
  if (jobData?.status === 'processing' && jobData.records_received > 0) {
    progress = Math.round((jobData.records_persisted / jobData.records_received) * 100)
  } else if (jobData?.status === 'completed') {
    progress = 100
  }

  return (
    <div className="bg-white dark:bg-gray-800 p-6 rounded-xl shadow-sm border border-gray-200 dark:border-gray-700">
      <div className="mb-6 space-y-4">
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">Dataset Code</label>
          <input
            type="text"
            value={code}
            onChange={(e) => setCode(e.target.value)}
            className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm dark:bg-gray-700 dark:border-gray-600 dark:text-white"
          />
        </div>
        <div>
          <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">Dataset Name</label>
          <input
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            className="mt-1 block w-full border-gray-300 rounded-md shadow-sm focus:ring-blue-500 focus:border-blue-500 sm:text-sm dark:bg-gray-700 dark:border-gray-600 dark:text-white"
          />
        </div>
      </div>

      <div
        {...getRootProps()}
        className={`border-2 border-dashed rounded-xl p-12 text-center cursor-pointer transition-colors ${
          isDragActive
            ? 'border-blue-500 bg-blue-50 dark:bg-blue-900/20'
            : 'border-gray-300 dark:border-gray-600 hover:border-blue-400 hover:bg-gray-50 dark:hover:bg-gray-700/50'
        }`}
      >
        <input {...getInputProps()} />
        {uploadMutation.isPending ? (
          <p className="text-gray-600 dark:text-gray-400">Uploading file to server...</p>
        ) : isDragActive ? (
          <p className="text-blue-600 font-medium">Drop the file here ...</p>
        ) : (
          <div className="space-y-2">
            <p className="text-gray-700 dark:text-gray-300 font-medium">
              Drag & drop a CSV or Excel file here, or click to select
            </p>
            <p className="text-sm text-gray-500 dark:text-gray-400">
              Only .csv and .xlsx files are supported
            </p>
          </div>
        )}
      </div>

      {uploadMutation.isError && (
        <div className="mt-4 p-4 bg-red-50 dark:bg-red-900/30 rounded-md text-red-700 dark:text-red-400 text-sm">
          {uploadMutation.error.message}
        </div>
      )}

      {/* ARQ Job Status Polling UI */}
      {activeJobId && jobData && (
        <div className="mt-8 border border-gray-200 dark:border-gray-700 rounded-lg p-6 space-y-4 bg-gray-50 dark:bg-gray-900">
          <div className="flex justify-between items-center">
            <h3 className="text-sm font-semibold text-gray-900 dark:text-white">
              Processing Status: <span className="uppercase tracking-wide">{jobData.status}</span>
            </h3>
            <span className="text-sm text-gray-500 dark:text-gray-400">Job ID: {activeJobId}</span>
          </div>

          <div className="relative pt-1">
            <div className="flex mb-2 items-center justify-between">
              <div>
                <span className="text-xs font-semibold inline-block py-1 px-2 uppercase rounded-full text-blue-600 bg-blue-200 dark:text-blue-200 dark:bg-blue-900">
                  {progress}% Complete
                </span>
              </div>
              <div className="text-right">
                <span className="text-xs font-semibold inline-block text-gray-600 dark:text-gray-400">
                  {jobData.records_persisted} / {jobData.records_received || '?'} records
                </span>
              </div>
            </div>
            <div className="overflow-hidden h-2 mb-4 text-xs flex rounded bg-gray-200 dark:bg-gray-700">
              <div
                style={{ width: `${progress}%` }}
                className={`shadow-none flex flex-col text-center whitespace-nowrap text-white justify-center transition-all duration-500 ${
                  jobData.status === 'failed'
                    ? 'bg-red-500'
                    : jobData.status === 'completed'
                    ? 'bg-green-500'
                    : 'bg-blue-500'
                }`}
              ></div>
            </div>
          </div>

          {jobData.status === 'failed' && (
            <div className="p-3 bg-red-100 dark:bg-red-900/50 text-red-700 dark:text-red-200 text-sm rounded-md border border-red-200 dark:border-red-800">
              <span className="font-bold">Error:</span> {jobData.error_message || 'Unknown processing error'}
            </div>
          )}

          {jobData.status === 'completed' && (
            <div className="p-3 bg-green-100 dark:bg-green-900/50 text-green-700 dark:text-green-200 text-sm rounded-md border border-green-200 dark:border-green-800">
              ✓ File successfully parsed and observations ingested into TimescaleDB.
            </div>
          )}
        </div>
      )}
    </div>
  )
}
