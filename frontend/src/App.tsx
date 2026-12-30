import { useEffect, useState } from 'react'
import axios from 'axios'

import {
  GraduationCap,
  CalendarDays,
  TicketCheck,
  ClipboardList,
  ChartNoAxesCombined,
  ShieldCheck,
  Database,
  Server,
  CheckCircle2,
  CircleAlert,
  LoaderCircle,
} from 'lucide-react'

const API_URL = 'http://127.0.0.1:8000'

type BackendStatus = 'checking' | 'connected' | 'disconnected'

const services = [
  {
    id: 'SVC-01',
    title: 'Examination Planning',
    description:
      'Configure examination cycles, schedules and examination rooms.',
    icon: CalendarDays,
  },
  {
    id: 'SVC-02',
    title: 'Eligibility & Hall Tickets',
    description:
      'Verify examination eligibility and manage student hall tickets.',
    icon: TicketCheck,
  },
  {
    id: 'SVC-03',
    title: 'Assessment Management',
    description:
      'Record, validate and submit student assessment marks.',
    icon: ClipboardList,
  },
  {
    id: 'SVC-04',
    title: 'Grading & Results',
    description:
      'Calculate grades, review results and publish grade cards.',
    icon: ChartNoAxesCombined,
  },
]

function App() {
  const [backendStatus, setBackendStatus] =
    useState<BackendStatus>('checking')

  const [backendVersion, setBackendVersion] = useState('—')

  const [databaseStatus, setDatabaseStatus] = useState<BackendStatus>('checking')

  useEffect(() => {
    async function checkBackend() {
      try {
        const response = await axios.get(
          `${API_URL}/api/v1/health`,
          { timeout: 5000 }
        )

        if (response.data.status === 'healthy') {
          setBackendStatus('connected')
          setBackendVersion(response.data.version)
        } else {
          setBackendStatus('disconnected')
        }
      } catch {
        setBackendStatus('disconnected')
      }
    }

    void checkBackend()
  }, [])

  useEffect(() => {
  async function checkDatabase() {
    try {
      const response = await axios.get(
        `${API_URL}/api/v1/health/database`,
        { timeout: 10000 }
      )

      if (
        response.data.status === 'healthy' &&
        response.data.connection === 'connected'
      ) {
        setDatabaseStatus('connected')
      } else {
        setDatabaseStatus('disconnected')
      }
    } catch {
      setDatabaseStatus('disconnected')
    }
  }

  void checkDatabase()
}, [])

  return (
    <div className="min-h-screen bg-slate-50">

      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-5">

          <div className="flex items-center gap-3">
            <div className="rounded-xl bg-blue-700 p-3 text-white">
              <GraduationCap size={28} />
            </div>

            <div>
              <h1 className="text-lg font-bold text-slate-900">
                Examinations & Grading ERP
              </h1>

              <p className="text-xs text-slate-500">
                Academic Administration System
              </p>
            </div>
          </div>

          <span className="rounded-full bg-slate-100 px-4 py-2 text-xs font-medium text-slate-600">
            Development v0.1.0
          </span>

        </div>
      </header>

      <main className="mx-auto max-w-7xl px-6 py-10">

        <section className="rounded-2xl bg-slate-900 px-8 py-10 text-white">

          <p className="mb-3 text-sm font-medium text-blue-300">
            HIGHER EDUCATION ERP
          </p>

          <h2 className="text-3xl font-bold md:text-4xl">
            Examination and Grading Management System
          </h2>

          <p className="mt-4 max-w-3xl leading-relaxed text-slate-300">
            A centralized platform for managing examination planning,
            student eligibility, academic assessments and result
            processing through secure role-based services.
          </p>

          <div className="mt-6 flex items-center gap-2 text-sm text-slate-300">
            <ShieldCheck size={19} />
            Authentication and role-based authorization planned
          </div>

        </section>

        <section className="mt-8">

          <h2 className="mb-4 text-xl font-semibold">
            System Status
          </h2>

          <div className="grid gap-4 md:grid-cols-3">

            <div className="rounded-xl border border-slate-200 bg-white p-5">
              <div className="mb-3 flex items-center gap-2 text-slate-500">
                <Server size={20} />
                Backend API
              </div>

              {backendStatus === 'checking' && (
                <div className="flex items-center gap-2 text-slate-600">
                  <LoaderCircle className="animate-spin" size={20} />
                  Checking connection
                </div>
              )}

              {backendStatus === 'connected' && (
                <div className="flex items-center gap-2 font-semibold text-green-700">
                  <CheckCircle2 size={20} />
                  Connected
                </div>
              )}

              {backendStatus === 'disconnected' && (
                <div className="flex items-center gap-2 font-semibold text-red-600">
                  <CircleAlert size={20} />
                  Disconnected
                </div>
              )}

              <p className="mt-2 text-sm text-slate-500">
                API version: {backendVersion}
              </p>
            </div>

            <div className="rounded-xl border border-slate-200 bg-white p-5">

              <div className="mb-3 flex items-center gap-2 text-slate-500">
                <Database size={20} />
                Database
              </div>

              {databaseStatus === 'checking' && (
                <div className="flex items-center gap-2 text-slate-600">
                  <LoaderCircle
                    className="animate-spin"
                    size={20}
                  />
                  Checking connection
                </div>
              )}

              {databaseStatus === 'connected' && (
                <div className="flex items-center gap-2 font-semibold text-green-700">
                  <CheckCircle2 size={20} />
                  Connected
                </div>
              )}

              {databaseStatus === 'disconnected' && (
                <div className="flex items-center gap-2 font-semibold text-red-600">
                  <CircleAlert size={20} />
                  Disconnected
                </div>
              )}

              <p className="mt-2 text-sm text-slate-500">
                PostgreSQL 16
              </p>

            </div>  

            <div className="rounded-xl border border-slate-200 bg-white p-5">
              <div className="mb-3 flex items-center gap-2 text-slate-500">
                <ShieldCheck size={20} />
                Security Service
              </div>

              <p className="font-semibold text-slate-800">
                JWT & RBAC
              </p>

              <p className="mt-2 text-sm text-slate-500">
                Implementation pending
              </p>
            </div>

          </div>

        </section>

        <section className="mt-8">

          <h2 className="mb-4 text-xl font-semibold">
            Core Functional Services
          </h2>

          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">

            {services.map((service) => {
              const Icon = service.icon

              return (
                <article
                  key={service.id}
                  className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm"
                >

                  <div className="mb-4 flex items-center justify-between">
                    <div className="rounded-lg bg-blue-50 p-3 text-blue-700">
                      <Icon size={25} />
                    </div>

                    <span className="text-xs font-medium text-slate-400">
                      {service.id}
                    </span>
                  </div>

                  <h3 className="font-semibold text-slate-900">
                    {service.title}
                  </h3>

                  <p className="mt-2 text-sm leading-relaxed text-slate-500">
                    {service.description}
                  </p>

                  <div className="mt-5 border-t border-slate-100 pt-3">
                    <span className="rounded-full bg-slate-100 px-3 py-1 text-xs text-slate-600">
                      Planned
                    </span>
                  </div>

                </article>
              )
            })}

          </div>

        </section>

      </main>

      <footer className="mt-8 border-t border-slate-200 bg-white py-5 text-center text-sm text-slate-500">
        Advanced Software Engineering | Examinations and Grading Module
      </footer>

    </div>
  )
}

export default App