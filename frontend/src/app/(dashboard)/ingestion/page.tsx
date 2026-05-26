import { IngestionUpload } from '@/components/ingestion/IngestionUpload'

export default function IngestionPage() {
  return (
    <div className="min-h-screen bg-gray-50 dark:bg-gray-900 p-8">
      <div className="max-w-4xl mx-auto space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900 dark:text-white">Data Ingestion</h1>
          <p className="mt-1 text-sm text-gray-500 dark:text-gray-400">
            Upload environmental observation datasets for asynchronous processing.
          </p>
        </div>

        <IngestionUpload />
      </div>
    </div>
  )
}
