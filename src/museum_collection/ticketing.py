"""Tickets, memberships and donations."""
from datetime import date

from .constants import MAX_TICKETS_PER_BOOKING, MEMBERSHIP_TIERS
from .errors import CapacityError, ConflictError, ValidationError
from .models import Donation, Membership, TicketBooking
from .utils import add_years, parse_date, percent_of
from .validation import (
    require_int, require_text, validate_email, validate_purpose,
    validate_tier,
)


class TicketingService:
    def __init__(self, repo, catalog, exhibitions):
        self.repo = repo
        self.catalog = catalog
        self.exhibitions = exhibitions

    # -- memberships -------------------------------------------------
    def create_membership(self, member_name, email, tier, start_date=None,
                          membership_id=None):
        tier = validate_tier(tier)
        email = validate_email(email)
        for existing in self.repo.list("memberships"):
            if existing.email == email and self.is_active(existing, start_date):
                raise ConflictError(f"an active membership already exists for {email}")
        start = parse_date(start_date or date.today(), "start_date")
        years = 100 if tier == "Lifetime" else 1
        membership = Membership(
            id=membership_id or self.repo.next_id("memberships"),
            member_name=require_text(member_name, "member_name"),
            email=email, tier=tier, start_date=start.isoformat(),
            end_date=add_years(start, years).isoformat(),
            price_cents=MEMBERSHIP_TIERS[tier]["price_cents"],
        )
        return self.repo.add("memberships", membership)

    def get_membership(self, membership_id):
        return self.repo.get("memberships", membership_id)

    def is_active(self, membership, on_date=None):
        moment = parse_date(on_date or date.today())
        return parse_date(membership.start_date) <= moment <= parse_date(membership.end_date)

    def renew_membership(self, membership_id, years=1):
        membership = self.get_membership(membership_id)
        if membership.tier == "Lifetime":
            raise ValidationError("lifetime memberships do not need renewal")
        years = require_int(years, "years", 1, 10)
        base = max(parse_date(membership.end_date), date.today())
        membership.end_date = add_years(base, years).isoformat()
        membership.price_cents += MEMBERSHIP_TIERS[membership.tier]["price_cents"] * years
        return membership

    def discount_percent(self, membership_id, on_date=None):
        if not membership_id:
            return 0
        membership = self.get_membership(membership_id)
        if not self.is_active(membership, on_date):
            raise ValidationError("membership is not active on that date")
        return MEMBERSHIP_TIERS[membership.tier]["discount_percent"]

    # -- tickets -----------------------------------------------------
    def booked_on(self, exhibition_id, visit_date):
        day = parse_date(visit_date).isoformat()
        return sum(b.quantity for b in self.repo.list("bookings")
                   if b.exhibition_id == exhibition_id
                   and b.visit_date == day and b.status != "Cancelled")

    def remaining_capacity(self, exhibition_id, visit_date):
        exhibition = self.exhibitions.get_exhibition(exhibition_id)
        gallery = self.catalog.get_gallery(exhibition.gallery_id)
        return gallery.capacity - self.booked_on(exhibition_id, visit_date)

    def quote(self, exhibition_id, quantity, membership_id="", visit_date=None):
        exhibition = self.exhibitions.get_exhibition(exhibition_id)
        quantity = require_int(quantity, "quantity", 1, MAX_TICKETS_PER_BOOKING)
        gross = exhibition.ticket_price_cents * quantity
        discount = percent_of(gross, self.discount_percent(membership_id, visit_date))
        return {"quantity": quantity, "gross_cents": gross,
                "discount_cents": discount, "total_cents": gross - discount}

    def book_tickets(self, exhibition_id, visitor_name, visit_date,
                     quantity=1, membership_id="", booking_id=None):
        exhibition = self.exhibitions.get_exhibition(exhibition_id)
        day = parse_date(visit_date, "visit_date")
        if not self.exhibitions.is_open_on(exhibition_id, day):
            raise ValidationError(
                f"exhibition is not open on {day.isoformat()} "
                f"({exhibition.start_date} to {exhibition.end_date})")
        quantity = require_int(quantity, "quantity", 1, MAX_TICKETS_PER_BOOKING)
        if quantity > self.remaining_capacity(exhibition_id, day):
            raise CapacityError("not enough remaining capacity for that date")
        price = self.quote(exhibition_id, quantity, membership_id, day)
        booking = TicketBooking(
            id=booking_id or self.repo.next_id("bookings"),
            exhibition_id=exhibition_id,
            visitor_name=require_text(visitor_name, "visitor_name"),
            visit_date=day.isoformat(), quantity=quantity,
            total_cents=price["total_cents"],
            discount_cents=price["discount_cents"],
            status="Confirmed", membership_id=membership_id or "",
        )
        return self.repo.add("bookings", booking)

    def get_booking(self, booking_id):
        return self.repo.get("bookings", booking_id)

    def cancel_booking(self, booking_id):
        booking = self.get_booking(booking_id)
        if booking.status == "Cancelled":
            raise ValidationError("booking is already cancelled")
        booking.status = "Cancelled"
        return booking

    def check_in(self, booking_id):
        booking = self.get_booking(booking_id)
        if booking.status != "Confirmed":
            raise ValidationError(f"cannot check in a {booking.status} booking")
        booking.status = "CheckedIn"
        return booking

    def list_bookings(self, exhibition_id=None, status=None):
        bookings = self.repo.list("bookings")
        if exhibition_id:
            bookings = [b for b in bookings if b.exhibition_id == exhibition_id]
        if status:
            bookings = [b for b in bookings if b.status == status]
        return sorted(bookings, key=lambda b: (b.visit_date, b.id))

    def ticket_revenue_cents(self, exhibition_id=None):
        return sum(b.total_cents for b in self.list_bookings(exhibition_id)
                   if b.status != "Cancelled")

    # -- donations ---------------------------------------------------
    def record_donation(self, donor_name, amount_cents, donation_date=None,
                        purpose="General", anonymous=False, donation_id=None):
        donation = Donation(
            id=donation_id or self.repo.next_id("donations"),
            donor_name=require_text(donor_name, "donor_name"),
            amount_cents=require_int(amount_cents, "amount_cents", 1),
            date=parse_date(donation_date or date.today(), "date").isoformat(),
            purpose=validate_purpose(purpose), anonymous=bool(anonymous),
        )
        return self.repo.add("donations", donation)

    def list_donations(self, purpose=None):
        donations = self.repo.list("donations")
        if purpose:
            donations = [d for d in donations if d.purpose == purpose]
        return sorted(donations, key=lambda d: (d.date, d.id))

    def donation_total_cents(self, purpose=None):
        return sum(d.amount_cents for d in self.list_donations(purpose))

    def public_donor_names(self):
        return sorted({d.donor_name for d in self.repo.list("donations")
                       if not d.anonymous})
