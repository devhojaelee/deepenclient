// Shared data storage for mock implementation
// In production, this would be replaced with database calls

export const mockResearch: { [customerId: string]: any } = {};
export const mockMeetings: { [customerId: string]: any[] } = {};
export const mockCustomers: any[] = [
  {
    id: 1,
    customer_name: "John Smith",
    company_name: "Samsung Electronics",
    title: "VP of Engineering",
    email: "john@samsung.com",
    phone: "+1-555-0123",
    address: "Seoul, South Korea",
    notes: "Key decision maker for enterprise solutions",
    status: "active",
    created_at: "2024-01-15",
    updated_at: "2024-01-15"
  }
];

let nextCustomerId = 2;
let nextMeetingId = 1;

export function addCustomer(customerData: any) {
  const newCustomer = {
    id: nextCustomerId++,
    ...customerData,
    created_at: new Date().toISOString(),
    updated_at: new Date().toISOString()
  };
  mockCustomers.push(newCustomer);
  return newCustomer;
}

export function addMeeting(customerId: string, meetingData: any) {
  if (!mockMeetings[customerId]) {
    mockMeetings[customerId] = [];
  }
  
  const newMeeting = {
    id: nextMeetingId++,
    customer_id: customerId,
    ...meetingData,
    created_at: new Date().toISOString()
  };
  
  mockMeetings[customerId].push(newMeeting);
  return newMeeting;
}

export function addResearch(customerId: string, researchData: any) {
  mockResearch[customerId] = {
    id: Date.now(),
    ...researchData,
    updated_at: new Date().toISOString()
  };
  return mockResearch[customerId];
}

export function getCustomer(customerId: number) {
  return mockCustomers.find(c => c.id === customerId);
}

export function getCustomerMeetings(customerId: string) {
  return mockMeetings[customerId] || [];
}

export function getCustomerResearch(customerId: string) {
  return mockResearch[customerId] || null;
}

export function getAllMeetings() {
  const allMeetings: any[] = [];
  Object.values(mockMeetings).forEach(customerMeetings => {
    allMeetings.push(...customerMeetings);
  });
  return allMeetings.sort((a, b) => new Date(b.created_at).getTime() - new Date(a.created_at).getTime());
}