import 'server-only'

import { createHmac, timingSafeEqual } from 'node:crypto'
import { NextRequest, NextResponse } from 'next/server'

type JwtClaims = {
  sub?: string
  user_id?: string
  organization_id?: string
  organization_slug?: string
  email?: string
  full_name?: string
  roles?: string[]
  exp?: number
}

type AuthContext = {
  token: string
  claims: JwtClaims
}

type AuthFailure = {
  response: NextResponse
}

function decodeBase64Url(value: string): string {
  const normalized = value.replace(/-/g, '+').replace(/_/g, '/')
  const padded = normalized.padEnd(normalized.length + ((4 - (normalized.length % 4)) % 4), '=')
  return Buffer.from(padded, 'base64').toString('utf-8')
}

function encodeSignature(input: string, secret: string): string {
  return createHmac('sha256', secret).update(input).digest('base64url')
}

function readVerifiedClaims(token: string, secret: string): JwtClaims {
  const parts = token.split('.')
  if (parts.length !== 3) {
    throw new Error('Malformed JWT.')
  }

  const [encodedHeader, encodedPayload, encodedSignature] = parts
  const header = JSON.parse(decodeBase64Url(encodedHeader)) as { alg?: string }

  if (header.alg !== 'HS256') {
    throw new Error('Unsupported JWT algorithm.')
  }

  const expectedSignature = encodeSignature(`${encodedHeader}.${encodedPayload}`, secret)
  const providedBuffer = Buffer.from(encodedSignature)
  const expectedBuffer = Buffer.from(expectedSignature)

  if (
    providedBuffer.length !== expectedBuffer.length ||
    !timingSafeEqual(providedBuffer, expectedBuffer)
  ) {
    throw new Error('Invalid JWT signature.')
  }

  const claims = JSON.parse(decodeBase64Url(encodedPayload)) as JwtClaims
  if (typeof claims.exp === 'number' && claims.exp * 1000 <= Date.now()) {
    throw new Error('JWT has expired.')
  }

  return claims
}

export function requireVerifiedSession(request: NextRequest): AuthContext | AuthFailure {
  const token = request.cookies.get('access_token')?.value
  if (!token) {
    return {
      response: NextResponse.json({ error: 'Unauthorized' }, { status: 401 }),
    }
  }

  const secret = process.env.JWT_SECRET_KEY
  if (!secret) {
    return {
      response: NextResponse.json(
        { error: 'JWT_SECRET_KEY is not configured for the frontend server.' },
        { status: 500 }
      ),
    }
  }

  try {
    const claims = readVerifiedClaims(token, secret)
    return { token, claims }
  } catch (error) {
    console.error('JWT verification failed:', error)
    return {
      response: NextResponse.json({ error: 'Invalid authentication token' }, { status: 401 }),
    }
  }
}

export function requireSuperadmin(request: NextRequest): AuthContext | AuthFailure {
  const auth = requireVerifiedSession(request)
  if ('response' in auth) {
    return auth
  }

  const roles = Array.isArray(auth.claims.roles) ? auth.claims.roles : []
  if (!roles.includes('superadmin')) {
    return {
      response: NextResponse.json({ error: 'Superadmin access required' }, { status: 403 }),
    }
  }

  return auth
}
