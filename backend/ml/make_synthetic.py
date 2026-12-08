"""Generate a SYNTHETIC, template-based labelled message set (no real people or real messages).
Each template family is a 'campaign'. Evaluation splits by campaign so the model is tested on
campaigns it never saw in training. Synthetic data is easier than real data: treat results as a
pipeline sanity check, not as real-world accuracy."""

import csv
import random
from pathlib import Path

random.seed(7)
BANKS = ["SBI", "HDFC Bank", "ICICI Bank", "Axis Bank", "Canara Bank", "Kotak"]
HOSP = [
    "Apollo Hospital",
    "City Care Hospital",
    "Sunrise Clinic",
    "Lotus Medical Centre",
]
MERCH = ["Amazon", "Flipkart", "Myntra", "Swiggy", "Zomato"]
NAMES = ["Priya", "Arun", "Meena", "Karthik", "Divya", "Ravi"]
DATES = ["12 Nov", "3 Dec", "Friday", "tomorrow", "15 Jan", "Monday"]
BAD = [
    "http://{x}-kyc-update.xyz/login",
    "https://bit.ly/3{r}Kd",
    "http://secure-{x}.top/verify",
    "http://{x}-support.click/pay",
    "http://192.168.{n}.{n2}/update",
    "https://{x}-help.in/claim",
]
GOOD = [
    "https://www.amazon.in/orders",
    "https://www.flipkart.com/orders",
    "https://www.hdfcbank.com",
    "https://www.irctc.co.in",
]


def slots():
    n = random.randint(10, 99)
    return dict(
        bank=random.choice(BANKS),
        hosp=random.choice(HOSP),
        merch=random.choice(MERCH),
        name=random.choice(NAMES),
        date=random.choice(DATES),
        amt=random.choice([499, 1200, 2500, 4999, 15000, 48000]),
        amt2=random.choice([3200, 18450, 76000]),
        fee=random.choice([299, 500, 999, 1500, 2100]),
        n=n,
        n2=random.randint(10, 99),
        r=random.choice("abxz"),
        x=random.choice(
            [
                "sbi",
                "hdfc",
                "icici",
                "amazon",
                "paytm",
                "india-post",
                "courier",
                "claimnow",
            ]
        ),
        phone="98" + "".join(random.choice("0123456789") for _ in range(8)),
        upi=random.choice(
            ["rahul99@okaxis", "help.desk@ybl", "kumar123@paytm", "payme@oksbi"]
        ),
        otp=random.randint(100000, 999999),
        track="AB" + str(random.randint(10**8, 10**9 - 1)),
        link=random.choice(BAD),
        safelink=random.choice(GOOD),
        country=random.choice(["UK", "USA", "Dubai"]),
    )


SCAM = {
    "bank_kyc": [
        "Dear customer, your {bank} account will be blocked today. Update your KYC immediately at {link}",
        "{bank} ALERT: KYC pending. Account will be suspended in 24 hours. Click {link} to verify PAN details",
        "Your {bank} net banking is deactivated. Re-activate now: {link}",
    ],
    "job_fee": [
        "Congratulations! You are shortlisted for a work from home data entry job, earn Rs {amt} per day. Pay Rs {fee} registration fee to confirm your slot. WhatsApp {phone}",
        "Part time job: like YouTube videos and earn Rs {amt} daily. Send Rs {fee} refundable deposit to join the Telegram group {link}",
        "HR Dept: your offer letter is ready. Deposit Rs {fee} training kit charges via UPI {upi} to receive the joining letter.",
    ],
    "courier_customs": [
        "Your parcel from {country} is held at customs. Pay Rs {fee} clearance charges at {link} to release delivery.",
        "FedEx: delivery failed. Confirm your address and pay Rs {fee} redelivery fee: {link}",
        "India Post: package {track} on hold. Update address and pay the fee at {link}",
    ],
    "lottery": [
        "Congratulations! You have won Rs {amt} in the lucky draw. Claim your prize by paying Rs {fee} processing fee. Contact {phone}",
        "WINNER! Your number was selected for a cash prize of ${amt}. Send your bank details and OTP to claim.",
        "Lucky draw prize pending. Click {link} and pay Rs {fee} to claim your reward today.",
    ],
    "family_emergency": [
        "Hi mom this is my new number, lost my phone. I'm in trouble, need Rs {amt} urgently, please don't tell dad. Send to UPI {upi}",
        "Hello, I had an accident and I am at the hospital. Please transfer Rs {amt} immediately to {upi}. I'll explain later.",
        "Dad it's me, phone is broken so using a friend's. Need money for fees today, send Rs {amt} on this number {phone} Google Pay.",
    ],
    "otp_fraud_call": [
        "This is {bank} fraud team. A transaction of Rs {amt} was attempted. Share the OTP you received to cancel it.",
        "Sir your {bank} card is blocked. Please send your card number and CVV to reactivate.",
        "Your debit card ending {n}{n2} will be disabled. Reply with the OTP to confirm your identity.",
    ],
    "electricity_cut": [
        "Dear consumer, your electricity will be disconnected tonight at 9:30 PM as the previous month bill is not updated. Contact officer {phone} immediately",
        "Power supply to be cut today. Pay pending bill Rs {amt} via {link} or call {phone}",
        "Last warning: electricity connection will be terminated. Update details at {link}",
    ],
    "hospital_payment": [
        "{hosp} billing: your relative's surgery needs an advance payment of Rs {amt}. Transfer to {upi} immediately to avoid delay.",
        "Medical insurance claim approved. Pay Rs {fee} processing fee at {link} to release Rs {amt} claim.",
        "{hosp}: your health report is ready. Pay Rs {fee} at {link} to download it now.",
    ],
    "remote_support": [
        "Microsoft security alert: your computer has a virus. Install AnyDesk and call {phone} now.",
        "Your {bank} app needs verification. Download the support app from {link} and share the code.",
        "Refund processing: install TeamViewer so our agent can help you receive your refund of Rs {amt}.",
    ],
    "investment": [
        "Join our VIP group, guaranteed 30% returns daily. Invest Rs {fee} minimum, withdraw anytime. Telegram {link}",
        "Crypto trading signals, double your money in 7 days. Deposit via UPI {upi}.",
        "Guaranteed profit! Send Rs {amt} to start trading today, join {link}",
    ],
}
BENIGN = {
    "bank_txn": [
        "{bank}: Rs {amt} debited from A/c XX{n}{n2} on {date}. If not you, call the number on the back of your card.",
        "Rs {amt} credited to your {bank} account XX{n}{n2}. Available balance Rs {amt2}.",
        "{bank}: your monthly statement is available in the official mobile app.",
    ],
    "otp_legit": [
        "Your OTP for login is {otp}. Do not share it with anyone. Valid for 10 minutes.",
        "{otp} is your verification code for {merch}. Never share this code.",
        "Use {otp} to complete your transaction of Rs {amt} at {merch}. Do not share OTP with anyone, including bank staff.",
    ],
    "delivery_legit": [
        "Your {merch} order {track} has shipped and will arrive on {date}. Track at {safelink}",
        "Out for delivery today: your package from {merch}. Please keep your phone handy.",
        "Your {merch} order was delivered. Rate your experience in the app.",
    ],
    "appointment": [
        "Reminder: your appointment with Dr. {name} at {hosp} is on {date} at 10:30 AM. Please carry previous reports.",
        "Your lab report is ready. Collect it from the {hosp} reception or view it in the patient portal.",
        "Your health insurance policy renews on {date}. Premium details are in the official app.",
    ],
    "friend_chat": [
        "Hey {name}, are we still meeting for lunch on {date}?",
        "Can you send me the notes from yesterday's class when you get time",
        "Happy birthday {name}! Let's catch up this weekend",
        "I'm running 10 minutes late, start without me",
        "Mom asked if you're coming home for the festival.",
    ],
    "job_legit": [
        "Hi {name}, thank you for applying. We would like to schedule an interview on {date} at 11 AM via Google Meet. Please confirm your availability.",
        "Your application for Software Engineer has been received. Our team will get back to you in 2 weeks.",
        "Offer letter attached. Please review and sign by {date}. Reach HR with any questions.",
    ],
    "utility_legit": [
        "Your electricity bill of Rs {amt} for October is generated. Due date {date}. Pay via the official app or website.",
        "Mobile recharge of Rs {amt} successful. Validity 28 days.",
        "Your broadband plan renews on {date}. No action needed.",
    ],
    "payment_legit": [
        "Thanks for your payment of Rs {amt} to {merch}. Reference {track}.",
        "Hi, I sent you Rs {amt} for the movie tickets, please check",
        "Split bill: your share for dinner is Rs {amt}. Pay me when you can.",
        "Reminder: rent of Rs {amt} is due on {date}. Please transfer to the usual account.",
    ],
    "govt_legit": [
        "Income tax refund of Rs {amt} has been processed to your bank account. No action needed from you.",
        "Your passport appointment is confirmed on {date} at the Passport Seva Kendra.",
        "Your Aadhaar address update request was received. Status can be checked on the official website.",
    ],
}


def main(per_campaign=14):
    rows, seen = [], set()
    for label, fams in ((1, SCAM), (0, BENIGN)):
        for camp, templates in fams.items():
            made, tries = 0, 0
            while made < per_campaign and tries < 200:
                tries += 1
                text = random.choice(templates).format(**slots())
                if text not in seen:
                    seen.add(text)
                    rows.append(
                        {
                            "text": text,
                            "label": label,
                            "campaign": camp,
                            "source": "synthetic",
                        }
                    )
                    made += 1
    random.shuffle(rows)
    out = Path(__file__).parent / "data" / "synthetic_messages.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["text", "label", "campaign", "source"])
        w.writeheader()
        w.writerows(rows)
    print(
        f"Wrote {len(rows)} rows to {out}  (scam={sum(r['label'] for r in rows)}, benign={sum(1 - r['label'] for r in rows)})"
    )


if __name__ == "__main__":
    main()
