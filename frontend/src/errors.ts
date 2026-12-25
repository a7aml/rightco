export const messageOf = (failure: unknown) =>
  failure instanceof Error ? failure.message : 'Something went wrong. Please try again.'
