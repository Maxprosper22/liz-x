export type Role = "customer" | "employee" | "manager" | "superadmin"

export interface User {
  id: string
  email: string
  name: string
  phone: string | null
  title: string | null
  role: Role
  bookable: boolean
  active: boolean
}

export interface Product {
  id: string
  name: string
  slug: string
  description: string
  category: string
  price: number
  stock: number
  location: string | null
  active: boolean
}

export interface Service {
  id: string
  name: string
  slug: string
  description: string
  category: string
  price: number
  duration_minutes: number
  location: string
  active: boolean
}

export interface CartItem {
  id: string
  kind: "product" | "service"
  ref_id: string
  name: string
  quantity: number
  unit_price: number
  line: number
  stock: number | null
}

export interface Cart {
  id: string
  items: CartItem[]
  total: number
  count: number
}

export interface OrderItem {
  id: string
  kind: string
  name: string
  quantity: number
  unit_price: number
}

export interface Order {
  id: string
  reference: string
  customer_name: string
  email: string
  phone: string
  status: string
  total: number
  note: string | null
  demo: boolean
  created_at: string | null
  paid_at: string | null
  items: OrderItem[]
}

export interface Staff {
  id: string
  name: string
  title: string | null
}

export interface Slot {
  starts_at: string
  staff_id: string
  staff_name: string
}

export interface Appointment {
  id: string
  service: Service | null
  staff: User | null
  customer_name: string
  email: string
  phone: string
  starts_at: string
  duration_minutes: number
  status: string
  notes: string | null
  calendar_token?: string
  google_url?: string
  ics_path?: string
}

export interface Reminder {
  id: string
  kind: string
  message: string
  sent_at: string | null
  appointment_id: string
  service: string | null
}

export interface Payment {
  reference: string
  mode: "demo" | "paystack"
  authorization_url: string | null
  message: string
}

export interface Studio {
  name: string
  line: string
  address: string
  hours: string
  city: string
}

export interface Envelope<T> {
  data: T
  page?: number
  limit?: number
  total?: number
  nextPage?: number | null
}
