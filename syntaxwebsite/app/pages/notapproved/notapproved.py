from flask import Blueprint, render_template, request, redirect, url_for, flash, session, abort
from app.models.user_ban import UserBan
from app.extensions import db, csrf, limiter, redis_controller
from app.models.user import User
from app.enums.BanType import BanType
from app.util import auth
from datetime import datetime

NotApprovedRoute = Blueprint('notapproved', __name__, template_folder="pages")

BanTypeToText = {
    BanType.Warning: "Warning",
    BanType.Day1Ban: "Banned for 1 day",
    BanType.Day3Ban: "Banned for 3 days",
    BanType.Day7Ban: "Banned for 7 days",
    BanType.Day14Ban: "Banned for 14 days",
    BanType.Day30Ban: "Banned for 30 days",
    BanType.Deleted: "Account Deleted",
}

@NotApprovedRoute.route("/not-approved", methods=["GET"])
def not_approved():
    CurrentUser: User = auth.GetCurrentUser()
    if CurrentUser is not None:
        return redirect("/")

    user_id = session.get("not-approved-viewer")
    if not user_id or not isinstance(user_id, int):
        abort(404)

    UserObj: User = User.query.filter_by(id=user_id).first()
    if UserObj is None:
        session.pop("not-approved-viewer", None)
        abort(404)

    if UserObj.accountstatus in [1, 4]:
        session.pop("not-approved-viewer", None)
        return redirect("/")

    LatestUserBanObj: UserBan = UserBan.query.filter_by(userid=UserObj.id, acknowledged=False).order_by(UserBan.id.desc()).first()
    if LatestUserBanObj is None:
        session.pop("not-approved-viewer", None)
        UserObj.accountstatus = 1
        db.session.commit()
        return redirect("/")

    hasBanExpired = False
    if LatestUserBanObj.expires_at and LatestUserBanObj.expires_at < datetime.utcnow():
        hasBanExpired = True

    return render_template("notapproved/banpage.html",
                           user=UserObj,
                           userban=LatestUserBanObj,
                           banText=BanTypeToText.get(LatestUserBanObj.ban_type, "Unknown Ban"),
                           hasBanExpired=hasBanExpired)

@NotApprovedRoute.route("/not-approved", methods=["POST"])
def not_approved_post():
    CurrentUser: User = auth.GetCurrentUser()
    if CurrentUser is not None:
        return redirect("/")

    user_id = session.get("not-approved-viewer")
    if not user_id or not isinstance(user_id, int):
        abort(404)

    UserObj: User = User.query.filter_by(id=user_id).first()
    if UserObj is None:
        session.pop("not-approved-viewer", None)
        abort(404)

    if UserObj.accountstatus != 0:
        session.pop("not-approved-viewer", None)
        return redirect("/")

    LatestUserBanObj: UserBan = UserBan.query.filter_by(userid=UserObj.id, acknowledged=False).order_by(UserBan.id.desc()).first()
    if LatestUserBanObj is None:
        session.pop("not-approved-viewer", None)
        UserObj.accountstatus = 1
        db.session.commit()
        return redirect("/")

    LatestUserBanObj.acknowledged = True
    UserObj.accountstatus = 1
    db.session.commit()

    session.pop("not-approved-viewer", None)
    flash("Your account has been reactivated", "success")
    return redirect("/login")
