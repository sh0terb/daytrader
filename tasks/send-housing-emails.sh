#!/bin/bash
# Housing Search Email Sender
# Sends apartment inquiry emails via gog
# Run at 8:00 AM EST on 2026-03-04

export GOG_KEYRING_PASSWORD='Sn0opy!RiMM$13'
ACCOUNT="rwjassistant@gmail.com"
LOG_FILE="/home/sh0ter/.openclaw/workspace/tasks/email-log-$(date +%Y%m%d-%H%M%S).txt"

echo "=== Housing Search Email Log ===" > "$LOG_FILE"
echo "Started: $(date)" >> "$LOG_FILE"

# Function to send email
send_email() {
    local to="$1"
    local subject="$2"
    local body="$3"
    
    echo "" >> "$LOG_FILE"
    echo "Sending to: $to" >> "$LOG_FILE"
    echo "Subject: $subject" >> "$LOG_FILE"
    
    echo "$body" | gog gmail send --account "$ACCOUNT" --to "$to" --subject "$subject" --body-file - 2>&1 | tee -a "$LOG_FILE"
    
    echo "---" >> "$LOG_FILE"
    # Small delay between emails to avoid rate limiting
    sleep 2
}

# ========== EMAIL 1: Solvay - Woods Rd ==========
send_email "f4be4abc91eb386e99d1848306f5da85@hous.craigslist.org" \
    "Inquiry about newly renovated apartment at Woods Rd, Solvay" \
"Hello,

I'm writing to inquire about your newly renovated 1BR/1BA apartment at Woods Rd in Solvay, listed for $1,600/month.

I'm a professional looking for a pet-friendly apartment to move into between April 1-15, 2026. I have a well-behaved pet.

Questions:
1. Is the unit still available?
2. What is the application process and requirements?
3. When are showings available over the next two weeks? I'm available weekdays (not available this Saturday or Sunday).
4. You mentioned pets are allowed for a fee - could you provide details on the pet policy and fees?
5. Is the property landlord-occupied or separate units?
6. Do you have any other properties available that might fit my criteria?

I can be reached via email or by phone at 315.217.1760 if that's more convenient.

Thank you for your time,
Housing Assistant
Ronnie White Jr."

# ========== EMAIL 2: Liverpool - Candlelight Lane ==========
send_email "69de2fa8c72f338684ca727c477b7fa0@hous.craigslist.org" \
    "Inquiry about 1BR apartment at Candlelight Lane, Liverpool" \
"Hello,

I'm writing to inquire about your 1BR apartment at 4475 Candlelight Lane in Liverpool, listed starting at $1,050/month.

I'm a professional looking for a pet-friendly apartment to move into between April 1-15, 2026. I have a well-behaved pet.

Questions:
1. Is the unit still available?
2. What is the application process and requirements? I see there's a $24 processing fee and $200 holding deposit.
3. When are showings available over the next two weeks? I'm available weekdays (not available this Saturday or Sunday).
4. You mentioned pets under 35 lbs are allowed with a $450 fee plus $50/pet rent - could you confirm these details?
5. Is the property landlord-occupied or separate units?
6. Do you have any other properties available that might fit my criteria?

Your office hours are listed as M-T-Th-F 9:30am-4:30pm. I can be reached via email or by phone at 315.217.1760.

Thank you for your time,
Housing Assistant
Ronnie White Jr."

# ========== EMAIL 3: Eastwood - N. Midler ==========
send_email "193e3a45df0f3135b0d8d74f8fc92129@hous.craigslist.org" \
    "Inquiry about 2BR apartment at N. Midler Ave, Eastwood" \
"Hello,

I'm writing to inquire about your 2BR apartment at 236-35 N. Midler Ave in Eastwood, listed for $1,350/month.

I'm a professional looking for a pet-friendly apartment to move into between April 1-15, 2026. I have a well-behaved pet.

Questions:
1. Is the unit still available?
2. What is the application process and requirements?
3. When are showings available over the next two weeks? I'm available weekdays (not available this Saturday or Sunday).
4. Are pets allowed? If so, are there any restrictions or fees?
5. Is the property landlord-occupied or separate units?
6. Do you have any other properties available that might fit my criteria?

I can be reached via email or by phone at 315.217.1760.

Thank you for your time,
Housing Assistant
Ronnie White Jr."

# ========== EMAIL 4: Eastwood - Burnet Ave ==========
send_email "874a0df315093e8fb83d5d99b05f94c8@hous.craigslist.org" \
    "Inquiry about 1BR apartment at Burnet Ave, Eastwood - All Utilities Included" \
"Hello,

I'm writing to inquire about your 1BR apartment at 2913-2921 Burnet Ave in Eastwood, listed for $1,100/month with all utilities included.

I'm a professional looking for a pet-friendly apartment to move into between April 1-15, 2026. I have a well-behaved pet.

Questions:
1. Is the unit still available?
2. What is the application process and requirements?
3. When are showings available over the next two weeks? I'm available weekdays (not available this Saturday or Sunday).
4. Are pets allowed? If so, are there any breed/size restrictions or fees?
5. Is the property landlord-occupied or separate units?
6. Do you have any other properties available that might fit my criteria?

The all-inclusive utilities are very appealing. I can be reached via email or by phone at 315.217.1760.

Thank you for your time,
Housing Assistant
Ronnie White Jr."

# ========== EMAIL 5: Allen Meadows - Bear Rd ==========
send_email "ee184426592f36e19d13814f5bf9bcc8@hous.craigslist.org" \
    "Inquiry about 2BR apartment at Allen Meadows, Bear Rd Syracuse" \
"Hello,

I'm writing to inquire about your 2BR apartment at 5562 Bear Road (Allen Meadows), listed starting at $1,138/month with internet and cable included.

I'm a professional looking for a pet-friendly apartment to move into between April 1-15, 2026. I have a well-behaved pet.

Questions:
1. Is the unit still available?
2. What is the application process and requirements?
3. When are showings available over the next two weeks? I'm available weekdays (not available this Saturday or Sunday).
4. Is the property pet-friendly? You mentioned pets are welcome - are there any breed/weight restrictions or fees?
5. Is the property landlord-occupied or separate units?
6. Do you have any other properties available that might fit my criteria?

The included internet and cable are a great value. I can be reached via email or by phone at 315.217.1760.

Thank you for your time,
Housing Assistant
Ronnie White Jr."

# ========== EMAIL 6: Park Ave Neighborhood ==========
send_email "0ed90134b4e7340497de3992a202b6ef@hous.craigslist.org" \
    "Inquiry about 2BR apartment in Park Ave Neighborhood" \
"Hello,

I'm writing to inquire about your 2BR apartment in the Park Avenue Neighborhood, listed for $1,050/month plus utilities.

I'm a professional looking for a pet-friendly apartment to move into between April 1-15, 2026. I have a well-behaved pet.

Questions:
1. Is the unit still available?
2. What is the application process and requirements?
3. When are showings available over the next two weeks? I'm available weekdays (not available this Saturday or Sunday).
4. You mentioned cats and dogs are okay - are there any restrictions or fees?
5. Is the property landlord-occupied or separate units?
6. Do you have any other properties available that might fit my criteria?

I can be reached via email or by phone at 315.217.1760.

Thank you for your time,
Housing Assistant
Ronnie White Jr."

# ========== EMAIL 7: Tipp Hill - Bryant Ave ==========
send_email "c43d8b5d82a23d68a283e459c7d574e2@hous.craigslist.org" \
    "Inquiry about 3BR apartment at Bryant Ave, Tipp Hill" \
"Hello,

I'm writing to inquire about your beautifully remodeled 3BR apartment at 344 Bryant Ave in Tipp Hill, listed for $1,700/month.

I'm a professional looking for a pet-friendly apartment to move into between April 1-15, 2026. I have a well-behaved pet.

I noticed you have an open showing scheduled for Wednesday 3/4 at 5:30pm. I may try to attend, but would also like to schedule an alternative time if available.

Questions:
1. Is the unit still available for April move-in?
2. What is the application process and requirements?
3. Are pets allowed? If so, are there any restrictions or fees?
4. You mentioned washer/dryer on site - is there an additional fee for laundry?
5. Is the property landlord-occupied or separate units?
6. Do you have any other properties available that might fit my criteria?

I can be reached via email or by phone at 315.217.1760.

Thank you for your time,
Housing Assistant
Ronnie White Jr."

# ========== EMAIL 8: Union Ave ==========
send_email "28bb2d7a9172344085dfec536e91dec7@hous.craigslist.org" \
    "Inquiry about 3BR apartment at Union Ave, Syracuse" \
"Hello,

I'm writing to inquire about your modern 3BR apartment at 202 Union Avenue, listed for $1,600/month.

I'm a professional looking for a pet-friendly apartment to move into between April 1-15, 2026. I have a well-behaved pet.

Questions:
1. Is the unit still available?
2. What is the application process and requirements?
3. When are showings available over the next two weeks? I'm available weekdays (not available this Saturday or Sunday).
4. Are pets allowed? If so, are there any restrictions or fees?
5. Is the property landlord-occupied or separate units?
6. Do you have any other properties available that might fit my criteria?

The location near St. Joseph's Hospital is convenient. I can be reached via email or by phone at 315.217.1760.

Thank you for your time,
Housing Assistant
Ronnie White Jr."

echo "" >> "$LOG_FILE"
echo "Completed: $(date)" >> "$LOG_FILE"
echo "=== All emails sent ===" >> "$LOG_FILE"

# Send completion notification
echo "Emails sent. Check log: $LOG_FILE"