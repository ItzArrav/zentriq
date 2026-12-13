var wo = { exports: {} }, gl = {}, xo = { exports: {} }, ve = {};
/**
 * @license React
 * react.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var ba;
function gf() {
  if (ba) return ve;
  ba = 1;
  var u = Symbol.for("react.element"), m = Symbol.for("react.portal"), a = Symbol.for("react.fragment"), x = Symbol.for("react.strict_mode"), S = Symbol.for("react.profiler"), j = Symbol.for("react.provider"), F = Symbol.for("react.context"), G = Symbol.for("react.forward_ref"), A = Symbol.for("react.suspense"), Y = Symbol.for("react.memo"), T = Symbol.for("react.lazy"), J = Symbol.iterator;
  function b(c) {
    return c === null || typeof c != "object" ? null : (c = J && c[J] || c["@@iterator"], typeof c == "function" ? c : null);
  }
  var se = { isMounted: function() {
    return !1;
  }, enqueueForceUpdate: function() {
  }, enqueueReplaceState: function() {
  }, enqueueSetState: function() {
  } }, V = Object.assign, X = {};
  function B(c, p, y) {
    this.props = c, this.context = p, this.refs = X, this.updater = y || se;
  }
  B.prototype.isReactComponent = {}, B.prototype.setState = function(c, p) {
    if (typeof c != "object" && typeof c != "function" && c != null) throw Error("setState(...): takes an object of state variables to update or a function which returns an object of state variables.");
    this.updater.enqueueSetState(this, c, p, "setState");
  }, B.prototype.forceUpdate = function(c) {
    this.updater.enqueueForceUpdate(this, c, "forceUpdate");
  };
  function fe() {
  }
  fe.prototype = B.prototype;
  function we(c, p, y) {
    this.props = c, this.context = p, this.refs = X, this.updater = y || se;
  }
  var _e = we.prototype = new fe();
  _e.constructor = we, V(_e, B.prototype), _e.isPureReactComponent = !0;
  var ee = Array.isArray, he = Object.prototype.hasOwnProperty, ge = { current: null }, D = { key: !0, ref: !0, __self: !0, __source: !0 };
  function C(c, p, y) {
    var k, E = {}, I = null, K = null;
    if (p != null) for (k in p.ref !== void 0 && (K = p.ref), p.key !== void 0 && (I = "" + p.key), p) he.call(p, k) && !D.hasOwnProperty(k) && (E[k] = p[k]);
    var re = arguments.length - 2;
    if (re === 1) E.children = y;
    else if (1 < re) {
      for (var te = Array(re), ne = 0; ne < re; ne++) te[ne] = arguments[ne + 2];
      E.children = te;
    }
    if (c && c.defaultProps) for (k in re = c.defaultProps, re) E[k] === void 0 && (E[k] = re[k]);
    return { $$typeof: u, type: c, key: I, ref: K, props: E, _owner: ge.current };
  }
  function ce(c, p) {
    return { $$typeof: u, type: c.type, key: p, ref: c.ref, props: c.props, _owner: c._owner };
  }
  function Z(c) {
    return typeof c == "object" && c !== null && c.$$typeof === u;
  }
  function pe(c) {
    var p = { "=": "=0", ":": "=2" };
    return "$" + c.replace(/[=:]/g, function(y) {
      return p[y];
    });
  }
  var ze = /\/+/g;
  function Ee(c, p) {
    return typeof c == "object" && c !== null && c.key != null ? pe("" + c.key) : p.toString(36);
  }
  function ke(c, p, y, k, E) {
    var I = typeof c;
    (I === "undefined" || I === "boolean") && (c = null);
    var K = !1;
    if (c === null) K = !0;
    else switch (I) {
      case "string":
      case "number":
        K = !0;
        break;
      case "object":
        switch (c.$$typeof) {
          case u:
          case m:
            K = !0;
        }
    }
    if (K) return K = c, E = E(K), c = k === "" ? "." + Ee(K, 0) : k, ee(E) ? (y = "", c != null && (y = c.replace(ze, "$&/") + "/"), ke(E, p, y, "", function(ne) {
      return ne;
    })) : E != null && (Z(E) && (E = ce(E, y + (!E.key || K && K.key === E.key ? "" : ("" + E.key).replace(ze, "$&/") + "/") + c)), p.push(E)), 1;
    if (K = 0, k = k === "" ? "." : k + ":", ee(c)) for (var re = 0; re < c.length; re++) {
      I = c[re];
      var te = k + Ee(I, re);
      K += ke(I, p, y, te, E);
    }
    else if (te = b(c), typeof te == "function") for (c = te.call(c), re = 0; !(I = c.next()).done; ) I = I.value, te = k + Ee(I, re++), K += ke(I, p, y, te, E);
    else if (I === "object") throw p = String(c), Error("Objects are not valid as a React child (found: " + (p === "[object Object]" ? "object with keys {" + Object.keys(c).join(", ") + "}" : p) + "). If you meant to render a collection of children, use an array instead.");
    return K;
  }
  function Te(c, p, y) {
    if (c == null) return c;
    var k = [], E = 0;
    return ke(c, k, "", "", function(I) {
      return p.call(y, I, E++);
    }), k;
  }
  function Re(c) {
    if (c._status === -1) {
      var p = c._result;
      p = p(), p.then(function(y) {
        (c._status === 0 || c._status === -1) && (c._status = 1, c._result = y);
      }, function(y) {
        (c._status === 0 || c._status === -1) && (c._status = 2, c._result = y);
      }), c._status === -1 && (c._status = 0, c._result = p);
    }
    if (c._status === 1) return c._result.default;
    throw c._result;
  }
  var ue = { current: null }, P = { transition: null }, H = { ReactCurrentDispatcher: ue, ReactCurrentBatchConfig: P, ReactCurrentOwner: ge };
  function M() {
    throw Error("act(...) is not supported in production builds of React.");
  }
  return ve.Children = { map: Te, forEach: function(c, p, y) {
    Te(c, function() {
      p.apply(this, arguments);
    }, y);
  }, count: function(c) {
    var p = 0;
    return Te(c, function() {
      p++;
    }), p;
  }, toArray: function(c) {
    return Te(c, function(p) {
      return p;
    }) || [];
  }, only: function(c) {
    if (!Z(c)) throw Error("React.Children.only expected to receive a single React element child.");
    return c;
  } }, ve.Component = B, ve.Fragment = a, ve.Profiler = S, ve.PureComponent = we, ve.StrictMode = x, ve.Suspense = A, ve.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = H, ve.act = M, ve.cloneElement = function(c, p, y) {
    if (c == null) throw Error("React.cloneElement(...): The argument must be a React element, but you passed " + c + ".");
    var k = V({}, c.props), E = c.key, I = c.ref, K = c._owner;
    if (p != null) {
      if (p.ref !== void 0 && (I = p.ref, K = ge.current), p.key !== void 0 && (E = "" + p.key), c.type && c.type.defaultProps) var re = c.type.defaultProps;
      for (te in p) he.call(p, te) && !D.hasOwnProperty(te) && (k[te] = p[te] === void 0 && re !== void 0 ? re[te] : p[te]);
    }
    var te = arguments.length - 2;
    if (te === 1) k.children = y;
    else if (1 < te) {
      re = Array(te);
      for (var ne = 0; ne < te; ne++) re[ne] = arguments[ne + 2];
      k.children = re;
    }
    return { $$typeof: u, type: c.type, key: E, ref: I, props: k, _owner: K };
  }, ve.createContext = function(c) {
    return c = { $$typeof: F, _currentValue: c, _currentValue2: c, _threadCount: 0, Provider: null, Consumer: null, _defaultValue: null, _globalName: null }, c.Provider = { $$typeof: j, _context: c }, c.Consumer = c;
  }, ve.createElement = C, ve.createFactory = function(c) {
    var p = C.bind(null, c);
    return p.type = c, p;
  }, ve.createRef = function() {
    return { current: null };
  }, ve.forwardRef = function(c) {
    return { $$typeof: G, render: c };
  }, ve.isValidElement = Z, ve.lazy = function(c) {
    return { $$typeof: T, _payload: { _status: -1, _result: c }, _init: Re };
  }, ve.memo = function(c, p) {
    return { $$typeof: Y, type: c, compare: p === void 0 ? null : p };
  }, ve.startTransition = function(c) {
    var p = P.transition;
    P.transition = {};
    try {
      c();
    } finally {
      P.transition = p;
    }
  }, ve.unstable_act = M, ve.useCallback = function(c, p) {
    return ue.current.useCallback(c, p);
  }, ve.useContext = function(c) {
    return ue.current.useContext(c);
  }, ve.useDebugValue = function() {
  }, ve.useDeferredValue = function(c) {
    return ue.current.useDeferredValue(c);
  }, ve.useEffect = function(c, p) {
    return ue.current.useEffect(c, p);
  }, ve.useId = function() {
    return ue.current.useId();
  }, ve.useImperativeHandle = function(c, p, y) {
    return ue.current.useImperativeHandle(c, p, y);
  }, ve.useInsertionEffect = function(c, p) {
    return ue.current.useInsertionEffect(c, p);
  }, ve.useLayoutEffect = function(c, p) {
    return ue.current.useLayoutEffect(c, p);
  }, ve.useMemo = function(c, p) {
    return ue.current.useMemo(c, p);
  }, ve.useReducer = function(c, p, y) {
    return ue.current.useReducer(c, p, y);
  }, ve.useRef = function(c) {
    return ue.current.useRef(c);
  }, ve.useState = function(c) {
    return ue.current.useState(c);
  }, ve.useSyncExternalStore = function(c, p, y) {
    return ue.current.useSyncExternalStore(c, p, y);
  }, ve.useTransition = function() {
    return ue.current.useTransition();
  }, ve.version = "18.3.1", ve;
}
var ec;
function No() {
  return ec || (ec = 1, xo.exports = gf()), xo.exports;
}
/**
 * @license React
 * react-jsx-runtime.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var tc;
function wf() {
  if (tc) return gl;
  tc = 1;
  var u = No(), m = Symbol.for("react.element"), a = Symbol.for("react.fragment"), x = Object.prototype.hasOwnProperty, S = u.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED.ReactCurrentOwner, j = { key: !0, ref: !0, __self: !0, __source: !0 };
  function F(G, A, Y) {
    var T, J = {}, b = null, se = null;
    Y !== void 0 && (b = "" + Y), A.key !== void 0 && (b = "" + A.key), A.ref !== void 0 && (se = A.ref);
    for (T in A) x.call(A, T) && !j.hasOwnProperty(T) && (J[T] = A[T]);
    if (G && G.defaultProps) for (T in A = G.defaultProps, A) J[T] === void 0 && (J[T] = A[T]);
    return { $$typeof: m, type: G, key: b, ref: se, props: J, _owner: S.current };
  }
  return gl.Fragment = a, gl.jsx = F, gl.jsxs = F, gl;
}
var nc;
function xf() {
  return nc || (nc = 1, wo.exports = wf()), wo.exports;
}
var o = xf(), L = No(), Ri = {}, ko = { exports: {} }, jt = {}, So = { exports: {} }, jo = {};
/**
 * @license React
 * scheduler.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var rc;
function kf() {
  return rc || (rc = 1, (function(u) {
    function m(P, H) {
      var M = P.length;
      P.push(H);
      e: for (; 0 < M; ) {
        var c = M - 1 >>> 1, p = P[c];
        if (0 < S(p, H)) P[c] = H, P[M] = p, M = c;
        else break e;
      }
    }
    function a(P) {
      return P.length === 0 ? null : P[0];
    }
    function x(P) {
      if (P.length === 0) return null;
      var H = P[0], M = P.pop();
      if (M !== H) {
        P[0] = M;
        e: for (var c = 0, p = P.length, y = p >>> 1; c < y; ) {
          var k = 2 * (c + 1) - 1, E = P[k], I = k + 1, K = P[I];
          if (0 > S(E, M)) I < p && 0 > S(K, E) ? (P[c] = K, P[I] = M, c = I) : (P[c] = E, P[k] = M, c = k);
          else if (I < p && 0 > S(K, M)) P[c] = K, P[I] = M, c = I;
          else break e;
        }
      }
      return H;
    }
    function S(P, H) {
      var M = P.sortIndex - H.sortIndex;
      return M !== 0 ? M : P.id - H.id;
    }
    if (typeof performance == "object" && typeof performance.now == "function") {
      var j = performance;
      u.unstable_now = function() {
        return j.now();
      };
    } else {
      var F = Date, G = F.now();
      u.unstable_now = function() {
        return F.now() - G;
      };
    }
    var A = [], Y = [], T = 1, J = null, b = 3, se = !1, V = !1, X = !1, B = typeof setTimeout == "function" ? setTimeout : null, fe = typeof clearTimeout == "function" ? clearTimeout : null, we = typeof setImmediate < "u" ? setImmediate : null;
    typeof navigator < "u" && navigator.scheduling !== void 0 && navigator.scheduling.isInputPending !== void 0 && navigator.scheduling.isInputPending.bind(navigator.scheduling);
    function _e(P) {
      for (var H = a(Y); H !== null; ) {
        if (H.callback === null) x(Y);
        else if (H.startTime <= P) x(Y), H.sortIndex = H.expirationTime, m(A, H);
        else break;
        H = a(Y);
      }
    }
    function ee(P) {
      if (X = !1, _e(P), !V) if (a(A) !== null) V = !0, Re(he);
      else {
        var H = a(Y);
        H !== null && ue(ee, H.startTime - P);
      }
    }
    function he(P, H) {
      V = !1, X && (X = !1, fe(C), C = -1), se = !0;
      var M = b;
      try {
        for (_e(H), J = a(A); J !== null && (!(J.expirationTime > H) || P && !pe()); ) {
          var c = J.callback;
          if (typeof c == "function") {
            J.callback = null, b = J.priorityLevel;
            var p = c(J.expirationTime <= H);
            H = u.unstable_now(), typeof p == "function" ? J.callback = p : J === a(A) && x(A), _e(H);
          } else x(A);
          J = a(A);
        }
        if (J !== null) var y = !0;
        else {
          var k = a(Y);
          k !== null && ue(ee, k.startTime - H), y = !1;
        }
        return y;
      } finally {
        J = null, b = M, se = !1;
      }
    }
    var ge = !1, D = null, C = -1, ce = 5, Z = -1;
    function pe() {
      return !(u.unstable_now() - Z < ce);
    }
    function ze() {
      if (D !== null) {
        var P = u.unstable_now();
        Z = P;
        var H = !0;
        try {
          H = D(!0, P);
        } finally {
          H ? Ee() : (ge = !1, D = null);
        }
      } else ge = !1;
    }
    var Ee;
    if (typeof we == "function") Ee = function() {
      we(ze);
    };
    else if (typeof MessageChannel < "u") {
      var ke = new MessageChannel(), Te = ke.port2;
      ke.port1.onmessage = ze, Ee = function() {
        Te.postMessage(null);
      };
    } else Ee = function() {
      B(ze, 0);
    };
    function Re(P) {
      D = P, ge || (ge = !0, Ee());
    }
    function ue(P, H) {
      C = B(function() {
        P(u.unstable_now());
      }, H);
    }
    u.unstable_IdlePriority = 5, u.unstable_ImmediatePriority = 1, u.unstable_LowPriority = 4, u.unstable_NormalPriority = 3, u.unstable_Profiling = null, u.unstable_UserBlockingPriority = 2, u.unstable_cancelCallback = function(P) {
      P.callback = null;
    }, u.unstable_continueExecution = function() {
      V || se || (V = !0, Re(he));
    }, u.unstable_forceFrameRate = function(P) {
      0 > P || 125 < P ? console.error("forceFrameRate takes a positive int between 0 and 125, forcing frame rates higher than 125 fps is not supported") : ce = 0 < P ? Math.floor(1e3 / P) : 5;
    }, u.unstable_getCurrentPriorityLevel = function() {
      return b;
    }, u.unstable_getFirstCallbackNode = function() {
      return a(A);
    }, u.unstable_next = function(P) {
      switch (b) {
        case 1:
        case 2:
        case 3:
          var H = 3;
          break;
        default:
          H = b;
      }
      var M = b;
      b = H;
      try {
        return P();
      } finally {
        b = M;
      }
    }, u.unstable_pauseExecution = function() {
    }, u.unstable_requestPaint = function() {
    }, u.unstable_runWithPriority = function(P, H) {
      switch (P) {
        case 1:
        case 2:
        case 3:
        case 4:
        case 5:
          break;
        default:
          P = 3;
      }
      var M = b;
      b = P;
      try {
        return H();
      } finally {
        b = M;
      }
    }, u.unstable_scheduleCallback = function(P, H, M) {
      var c = u.unstable_now();
      switch (typeof M == "object" && M !== null ? (M = M.delay, M = typeof M == "number" && 0 < M ? c + M : c) : M = c, P) {
        case 1:
          var p = -1;
          break;
        case 2:
          p = 250;
          break;
        case 5:
          p = 1073741823;
          break;
        case 4:
          p = 1e4;
          break;
        default:
          p = 5e3;
      }
      return p = M + p, P = { id: T++, callback: H, priorityLevel: P, startTime: M, expirationTime: p, sortIndex: -1 }, M > c ? (P.sortIndex = M, m(Y, P), a(A) === null && P === a(Y) && (X ? (fe(C), C = -1) : X = !0, ue(ee, M - c))) : (P.sortIndex = p, m(A, P), V || se || (V = !0, Re(he))), P;
    }, u.unstable_shouldYield = pe, u.unstable_wrapCallback = function(P) {
      var H = b;
      return function() {
        var M = b;
        b = H;
        try {
          return P.apply(this, arguments);
        } finally {
          b = M;
        }
      };
    };
  })(jo)), jo;
}
var lc;
function Sf() {
  return lc || (lc = 1, So.exports = kf()), So.exports;
}
/**
 * @license React
 * react-dom.production.min.js
 *
 * Copyright (c) Facebook, Inc. and its affiliates.
 *
 * This source code is licensed under the MIT license found in the
 * LICENSE file in the root directory of this source tree.
 */
var ic;
function jf() {
  if (ic) return jt;
  ic = 1;
  var u = No(), m = Sf();
  function a(e) {
    for (var t = "https://reactjs.org/docs/error-decoder.html?invariant=" + e, n = 1; n < arguments.length; n++) t += "&args[]=" + encodeURIComponent(arguments[n]);
    return "Minified React error #" + e + "; visit " + t + " for the full message or use the non-minified dev environment for full errors and additional helpful warnings.";
  }
  var x = /* @__PURE__ */ new Set(), S = {};
  function j(e, t) {
    F(e, t), F(e + "Capture", t);
  }
  function F(e, t) {
    for (S[e] = t, e = 0; e < t.length; e++) x.add(t[e]);
  }
  var G = !(typeof window > "u" || typeof window.document > "u" || typeof window.document.createElement > "u"), A = Object.prototype.hasOwnProperty, Y = /^[:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD][:A-Z_a-z\u00C0-\u00D6\u00D8-\u00F6\u00F8-\u02FF\u0370-\u037D\u037F-\u1FFF\u200C-\u200D\u2070-\u218F\u2C00-\u2FEF\u3001-\uD7FF\uF900-\uFDCF\uFDF0-\uFFFD\-.0-9\u00B7\u0300-\u036F\u203F-\u2040]*$/, T = {}, J = {};
  function b(e) {
    return A.call(J, e) ? !0 : A.call(T, e) ? !1 : Y.test(e) ? J[e] = !0 : (T[e] = !0, !1);
  }
  function se(e, t, n, r) {
    if (n !== null && n.type === 0) return !1;
    switch (typeof t) {
      case "function":
      case "symbol":
        return !0;
      case "boolean":
        return r ? !1 : n !== null ? !n.acceptsBooleans : (e = e.toLowerCase().slice(0, 5), e !== "data-" && e !== "aria-");
      default:
        return !1;
    }
  }
  function V(e, t, n, r) {
    if (t === null || typeof t > "u" || se(e, t, n, r)) return !0;
    if (r) return !1;
    if (n !== null) switch (n.type) {
      case 3:
        return !t;
      case 4:
        return t === !1;
      case 5:
        return isNaN(t);
      case 6:
        return isNaN(t) || 1 > t;
    }
    return !1;
  }
  function X(e, t, n, r, l, i, s) {
    this.acceptsBooleans = t === 2 || t === 3 || t === 4, this.attributeName = r, this.attributeNamespace = l, this.mustUseProperty = n, this.propertyName = e, this.type = t, this.sanitizeURL = i, this.removeEmptyString = s;
  }
  var B = {};
  "children dangerouslySetInnerHTML defaultValue defaultChecked innerHTML suppressContentEditableWarning suppressHydrationWarning style".split(" ").forEach(function(e) {
    B[e] = new X(e, 0, !1, e, null, !1, !1);
  }), [["acceptCharset", "accept-charset"], ["className", "class"], ["htmlFor", "for"], ["httpEquiv", "http-equiv"]].forEach(function(e) {
    var t = e[0];
    B[t] = new X(t, 1, !1, e[1], null, !1, !1);
  }), ["contentEditable", "draggable", "spellCheck", "value"].forEach(function(e) {
    B[e] = new X(e, 2, !1, e.toLowerCase(), null, !1, !1);
  }), ["autoReverse", "externalResourcesRequired", "focusable", "preserveAlpha"].forEach(function(e) {
    B[e] = new X(e, 2, !1, e, null, !1, !1);
  }), "allowFullScreen async autoFocus autoPlay controls default defer disabled disablePictureInPicture disableRemotePlayback formNoValidate hidden loop noModule noValidate open playsInline readOnly required reversed scoped seamless itemScope".split(" ").forEach(function(e) {
    B[e] = new X(e, 3, !1, e.toLowerCase(), null, !1, !1);
  }), ["checked", "multiple", "muted", "selected"].forEach(function(e) {
    B[e] = new X(e, 3, !0, e, null, !1, !1);
  }), ["capture", "download"].forEach(function(e) {
    B[e] = new X(e, 4, !1, e, null, !1, !1);
  }), ["cols", "rows", "size", "span"].forEach(function(e) {
    B[e] = new X(e, 6, !1, e, null, !1, !1);
  }), ["rowSpan", "start"].forEach(function(e) {
    B[e] = new X(e, 5, !1, e.toLowerCase(), null, !1, !1);
  });
  var fe = /[\-:]([a-z])/g;
  function we(e) {
    return e[1].toUpperCase();
  }
  "accent-height alignment-baseline arabic-form baseline-shift cap-height clip-path clip-rule color-interpolation color-interpolation-filters color-profile color-rendering dominant-baseline enable-background fill-opacity fill-rule flood-color flood-opacity font-family font-size font-size-adjust font-stretch font-style font-variant font-weight glyph-name glyph-orientation-horizontal glyph-orientation-vertical horiz-adv-x horiz-origin-x image-rendering letter-spacing lighting-color marker-end marker-mid marker-start overline-position overline-thickness paint-order panose-1 pointer-events rendering-intent shape-rendering stop-color stop-opacity strikethrough-position strikethrough-thickness stroke-dasharray stroke-dashoffset stroke-linecap stroke-linejoin stroke-miterlimit stroke-opacity stroke-width text-anchor text-decoration text-rendering underline-position underline-thickness unicode-bidi unicode-range units-per-em v-alphabetic v-hanging v-ideographic v-mathematical vector-effect vert-adv-y vert-origin-x vert-origin-y word-spacing writing-mode xmlns:xlink x-height".split(" ").forEach(function(e) {
    var t = e.replace(
      fe,
      we
    );
    B[t] = new X(t, 1, !1, e, null, !1, !1);
  }), "xlink:actuate xlink:arcrole xlink:role xlink:show xlink:title xlink:type".split(" ").forEach(function(e) {
    var t = e.replace(fe, we);
    B[t] = new X(t, 1, !1, e, "http://www.w3.org/1999/xlink", !1, !1);
  }), ["xml:base", "xml:lang", "xml:space"].forEach(function(e) {
    var t = e.replace(fe, we);
    B[t] = new X(t, 1, !1, e, "http://www.w3.org/XML/1998/namespace", !1, !1);
  }), ["tabIndex", "crossOrigin"].forEach(function(e) {
    B[e] = new X(e, 1, !1, e.toLowerCase(), null, !1, !1);
  }), B.xlinkHref = new X("xlinkHref", 1, !1, "xlink:href", "http://www.w3.org/1999/xlink", !0, !1), ["src", "href", "action", "formAction"].forEach(function(e) {
    B[e] = new X(e, 1, !1, e.toLowerCase(), null, !0, !0);
  });
  function _e(e, t, n, r) {
    var l = B.hasOwnProperty(t) ? B[t] : null;
    (l !== null ? l.type !== 0 : r || !(2 < t.length) || t[0] !== "o" && t[0] !== "O" || t[1] !== "n" && t[1] !== "N") && (V(t, n, l, r) && (n = null), r || l === null ? b(t) && (n === null ? e.removeAttribute(t) : e.setAttribute(t, "" + n)) : l.mustUseProperty ? e[l.propertyName] = n === null ? l.type === 3 ? !1 : "" : n : (t = l.attributeName, r = l.attributeNamespace, n === null ? e.removeAttribute(t) : (l = l.type, n = l === 3 || l === 4 && n === !0 ? "" : "" + n, r ? e.setAttributeNS(r, t, n) : e.setAttribute(t, n))));
  }
  var ee = u.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED, he = Symbol.for("react.element"), ge = Symbol.for("react.portal"), D = Symbol.for("react.fragment"), C = Symbol.for("react.strict_mode"), ce = Symbol.for("react.profiler"), Z = Symbol.for("react.provider"), pe = Symbol.for("react.context"), ze = Symbol.for("react.forward_ref"), Ee = Symbol.for("react.suspense"), ke = Symbol.for("react.suspense_list"), Te = Symbol.for("react.memo"), Re = Symbol.for("react.lazy"), ue = Symbol.for("react.offscreen"), P = Symbol.iterator;
  function H(e) {
    return e === null || typeof e != "object" ? null : (e = P && e[P] || e["@@iterator"], typeof e == "function" ? e : null);
  }
  var M = Object.assign, c;
  function p(e) {
    if (c === void 0) try {
      throw Error();
    } catch (n) {
      var t = n.stack.trim().match(/\n( *(at )?)/);
      c = t && t[1] || "";
    }
    return `
` + c + e;
  }
  var y = !1;
  function k(e, t) {
    if (!e || y) return "";
    y = !0;
    var n = Error.prepareStackTrace;
    Error.prepareStackTrace = void 0;
    try {
      if (t) if (t = function() {
        throw Error();
      }, Object.defineProperty(t.prototype, "props", { set: function() {
        throw Error();
      } }), typeof Reflect == "object" && Reflect.construct) {
        try {
          Reflect.construct(t, []);
        } catch (w) {
          var r = w;
        }
        Reflect.construct(e, [], t);
      } else {
        try {
          t.call();
        } catch (w) {
          r = w;
        }
        e.call(t.prototype);
      }
      else {
        try {
          throw Error();
        } catch (w) {
          r = w;
        }
        e();
      }
    } catch (w) {
      if (w && r && typeof w.stack == "string") {
        for (var l = w.stack.split(`
`), i = r.stack.split(`
`), s = l.length - 1, d = i.length - 1; 1 <= s && 0 <= d && l[s] !== i[d]; ) d--;
        for (; 1 <= s && 0 <= d; s--, d--) if (l[s] !== i[d]) {
          if (s !== 1 || d !== 1)
            do
              if (s--, d--, 0 > d || l[s] !== i[d]) {
                var f = `
` + l[s].replace(" at new ", " at ");
                return e.displayName && f.includes("<anonymous>") && (f = f.replace("<anonymous>", e.displayName)), f;
              }
            while (1 <= s && 0 <= d);
          break;
        }
      }
    } finally {
      y = !1, Error.prepareStackTrace = n;
    }
    return (e = e ? e.displayName || e.name : "") ? p(e) : "";
  }
  function E(e) {
    switch (e.tag) {
      case 5:
        return p(e.type);
      case 16:
        return p("Lazy");
      case 13:
        return p("Suspense");
      case 19:
        return p("SuspenseList");
      case 0:
      case 2:
      case 15:
        return e = k(e.type, !1), e;
      case 11:
        return e = k(e.type.render, !1), e;
      case 1:
        return e = k(e.type, !0), e;
      default:
        return "";
    }
  }
  function I(e) {
    if (e == null) return null;
    if (typeof e == "function") return e.displayName || e.name || null;
    if (typeof e == "string") return e;
    switch (e) {
      case D:
        return "Fragment";
      case ge:
        return "Portal";
      case ce:
        return "Profiler";
      case C:
        return "StrictMode";
      case Ee:
        return "Suspense";
      case ke:
        return "SuspenseList";
    }
    if (typeof e == "object") switch (e.$$typeof) {
      case pe:
        return (e.displayName || "Context") + ".Consumer";
      case Z:
        return (e._context.displayName || "Context") + ".Provider";
      case ze:
        var t = e.render;
        return e = e.displayName, e || (e = t.displayName || t.name || "", e = e !== "" ? "ForwardRef(" + e + ")" : "ForwardRef"), e;
      case Te:
        return t = e.displayName || null, t !== null ? t : I(e.type) || "Memo";
      case Re:
        t = e._payload, e = e._init;
        try {
          return I(e(t));
        } catch {
        }
    }
    return null;
  }
  function K(e) {
    var t = e.type;
    switch (e.tag) {
      case 24:
        return "Cache";
      case 9:
        return (t.displayName || "Context") + ".Consumer";
      case 10:
        return (t._context.displayName || "Context") + ".Provider";
      case 18:
        return "DehydratedFragment";
      case 11:
        return e = t.render, e = e.displayName || e.name || "", t.displayName || (e !== "" ? "ForwardRef(" + e + ")" : "ForwardRef");
      case 7:
        return "Fragment";
      case 5:
        return t;
      case 4:
        return "Portal";
      case 3:
        return "Root";
      case 6:
        return "Text";
      case 16:
        return I(t);
      case 8:
        return t === C ? "StrictMode" : "Mode";
      case 22:
        return "Offscreen";
      case 12:
        return "Profiler";
      case 21:
        return "Scope";
      case 13:
        return "Suspense";
      case 19:
        return "SuspenseList";
      case 25:
        return "TracingMarker";
      case 1:
      case 0:
      case 17:
      case 2:
      case 14:
      case 15:
        if (typeof t == "function") return t.displayName || t.name || null;
        if (typeof t == "string") return t;
    }
    return null;
  }
  function re(e) {
    switch (typeof e) {
      case "boolean":
      case "number":
      case "string":
      case "undefined":
        return e;
      case "object":
        return e;
      default:
        return "";
    }
  }
  function te(e) {
    var t = e.type;
    return (e = e.nodeName) && e.toLowerCase() === "input" && (t === "checkbox" || t === "radio");
  }
  function ne(e) {
    var t = te(e) ? "checked" : "value", n = Object.getOwnPropertyDescriptor(e.constructor.prototype, t), r = "" + e[t];
    if (!e.hasOwnProperty(t) && typeof n < "u" && typeof n.get == "function" && typeof n.set == "function") {
      var l = n.get, i = n.set;
      return Object.defineProperty(e, t, { configurable: !0, get: function() {
        return l.call(this);
      }, set: function(s) {
        r = "" + s, i.call(this, s);
      } }), Object.defineProperty(e, t, { enumerable: n.enumerable }), { getValue: function() {
        return r;
      }, setValue: function(s) {
        r = "" + s;
      }, stopTracking: function() {
        e._valueTracker = null, delete e[t];
      } };
    }
  }
  function de(e) {
    e._valueTracker || (e._valueTracker = ne(e));
  }
  function ye(e) {
    if (!e) return !1;
    var t = e._valueTracker;
    if (!t) return !0;
    var n = t.getValue(), r = "";
    return e && (r = te(e) ? e.checked ? "true" : "false" : e.value), e = r, e !== n ? (t.setValue(e), !0) : !1;
  }
  function Me(e) {
    if (e = e || (typeof document < "u" ? document : void 0), typeof e > "u") return null;
    try {
      return e.activeElement || e.body;
    } catch {
      return e.body;
    }
  }
  function Ge(e, t) {
    var n = t.checked;
    return M({}, t, { defaultChecked: void 0, defaultValue: void 0, value: void 0, checked: n ?? e._wrapperState.initialChecked });
  }
  function Ce(e, t) {
    var n = t.defaultValue == null ? "" : t.defaultValue, r = t.checked != null ? t.checked : t.defaultChecked;
    n = re(t.value != null ? t.value : n), e._wrapperState = { initialChecked: r, initialValue: n, controlled: t.type === "checkbox" || t.type === "radio" ? t.checked != null : t.value != null };
  }
  function ln(e, t) {
    t = t.checked, t != null && _e(e, "checked", t, !1);
  }
  function Oe(e, t) {
    ln(e, t);
    var n = re(t.value), r = t.type;
    if (n != null) r === "number" ? (n === 0 && e.value === "" || e.value != n) && (e.value = "" + n) : e.value !== "" + n && (e.value = "" + n);
    else if (r === "submit" || r === "reset") {
      e.removeAttribute("value");
      return;
    }
    t.hasOwnProperty("value") ? Fe(e, t.type, n) : t.hasOwnProperty("defaultValue") && Fe(e, t.type, re(t.defaultValue)), t.checked == null && t.defaultChecked != null && (e.defaultChecked = !!t.defaultChecked);
  }
  function tt(e, t, n) {
    if (t.hasOwnProperty("value") || t.hasOwnProperty("defaultValue")) {
      var r = t.type;
      if (!(r !== "submit" && r !== "reset" || t.value !== void 0 && t.value !== null)) return;
      t = "" + e._wrapperState.initialValue, n || t === e.value || (e.value = t), e.defaultValue = t;
    }
    n = e.name, n !== "" && (e.name = ""), e.defaultChecked = !!e._wrapperState.initialChecked, n !== "" && (e.name = n);
  }
  function Fe(e, t, n) {
    (t !== "number" || Me(e.ownerDocument) !== e) && (n == null ? e.defaultValue = "" + e._wrapperState.initialValue : e.defaultValue !== "" + n && (e.defaultValue = "" + n));
  }
  var xe = Array.isArray;
  function pt(e, t, n, r) {
    if (e = e.options, t) {
      t = {};
      for (var l = 0; l < n.length; l++) t["$" + n[l]] = !0;
      for (n = 0; n < e.length; n++) l = t.hasOwnProperty("$" + e[n].value), e[n].selected !== l && (e[n].selected = l), l && r && (e[n].defaultSelected = !0);
    } else {
      for (n = "" + re(n), t = null, l = 0; l < e.length; l++) {
        if (e[l].value === n) {
          e[l].selected = !0, r && (e[l].defaultSelected = !0);
          return;
        }
        t !== null || e[l].disabled || (t = e[l]);
      }
      t !== null && (t.selected = !0);
    }
  }
  function Et(e, t) {
    if (t.dangerouslySetInnerHTML != null) throw Error(a(91));
    return M({}, t, { value: void 0, defaultValue: void 0, children: "" + e._wrapperState.initialValue });
  }
  function It(e, t) {
    var n = t.value;
    if (n == null) {
      if (n = t.children, t = t.defaultValue, n != null) {
        if (t != null) throw Error(a(92));
        if (xe(n)) {
          if (1 < n.length) throw Error(a(93));
          n = n[0];
        }
        t = n;
      }
      t == null && (t = ""), n = t;
    }
    e._wrapperState = { initialValue: re(n) };
  }
  function Dt(e, t) {
    var n = re(t.value), r = re(t.defaultValue);
    n != null && (n = "" + n, n !== e.value && (e.value = n), t.defaultValue == null && e.defaultValue !== n && (e.defaultValue = n)), r != null && (e.defaultValue = "" + r);
  }
  function sn(e) {
    var t = e.textContent;
    t === e._wrapperState.initialValue && t !== "" && t !== null && (e.value = t);
  }
  function ht(e) {
    switch (e) {
      case "svg":
        return "http://www.w3.org/2000/svg";
      case "math":
        return "http://www.w3.org/1998/Math/MathML";
      default:
        return "http://www.w3.org/1999/xhtml";
    }
  }
  function on(e, t) {
    return e == null || e === "http://www.w3.org/1999/xhtml" ? ht(t) : e === "http://www.w3.org/2000/svg" && t === "foreignObject" ? "http://www.w3.org/1999/xhtml" : e;
  }
  var Gt, xn = (function(e) {
    return typeof MSApp < "u" && MSApp.execUnsafeLocalFunction ? function(t, n, r, l) {
      MSApp.execUnsafeLocalFunction(function() {
        return e(t, n, r, l);
      });
    } : e;
  })(function(e, t) {
    if (e.namespaceURI !== "http://www.w3.org/2000/svg" || "innerHTML" in e) e.innerHTML = t;
    else {
      for (Gt = Gt || document.createElement("div"), Gt.innerHTML = "<svg>" + t.valueOf().toString() + "</svg>", t = Gt.firstChild; e.firstChild; ) e.removeChild(e.firstChild);
      for (; t.firstChild; ) e.appendChild(t.firstChild);
    }
  });
  function nt(e, t) {
    if (t) {
      var n = e.firstChild;
      if (n && n === e.lastChild && n.nodeType === 3) {
        n.nodeValue = t;
        return;
      }
    }
    e.textContent = t;
  }
  var Yt = {
    animationIterationCount: !0,
    aspectRatio: !0,
    borderImageOutset: !0,
    borderImageSlice: !0,
    borderImageWidth: !0,
    boxFlex: !0,
    boxFlexGroup: !0,
    boxOrdinalGroup: !0,
    columnCount: !0,
    columns: !0,
    flex: !0,
    flexGrow: !0,
    flexPositive: !0,
    flexShrink: !0,
    flexNegative: !0,
    flexOrder: !0,
    gridArea: !0,
    gridRow: !0,
    gridRowEnd: !0,
    gridRowSpan: !0,
    gridRowStart: !0,
    gridColumn: !0,
    gridColumnEnd: !0,
    gridColumnSpan: !0,
    gridColumnStart: !0,
    fontWeight: !0,
    lineClamp: !0,
    lineHeight: !0,
    opacity: !0,
    order: !0,
    orphans: !0,
    tabSize: !0,
    widows: !0,
    zIndex: !0,
    zoom: !0,
    fillOpacity: !0,
    floodOpacity: !0,
    stopOpacity: !0,
    strokeDasharray: !0,
    strokeDashoffset: !0,
    strokeMiterlimit: !0,
    strokeOpacity: !0,
    strokeWidth: !0
  }, Ii = ["Webkit", "ms", "Moz", "O"];
  Object.keys(Yt).forEach(function(e) {
    Ii.forEach(function(t) {
      t = t + e.charAt(0).toUpperCase() + e.substring(1), Yt[t] = Yt[e];
    });
  });
  function Ar(e, t, n) {
    return t == null || typeof t == "boolean" || t === "" ? "" : n || typeof t != "number" || t === 0 || Yt.hasOwnProperty(e) && Yt[e] ? ("" + t).trim() : t + "px";
  }
  function un(e, t) {
    e = e.style;
    for (var n in t) if (t.hasOwnProperty(n)) {
      var r = n.indexOf("--") === 0, l = Ar(n, t[n], r);
      n === "float" && (n = "cssFloat"), r ? e.setProperty(n, l) : e[n] = l;
    }
  }
  var Wn = M({ menuitem: !0 }, { area: !0, base: !0, br: !0, col: !0, embed: !0, hr: !0, img: !0, input: !0, keygen: !0, link: !0, meta: !0, param: !0, source: !0, track: !0, wbr: !0 });
  function an(e, t) {
    if (t) {
      if (Wn[e] && (t.children != null || t.dangerouslySetInnerHTML != null)) throw Error(a(137, e));
      if (t.dangerouslySetInnerHTML != null) {
        if (t.children != null) throw Error(a(60));
        if (typeof t.dangerouslySetInnerHTML != "object" || !("__html" in t.dangerouslySetInnerHTML)) throw Error(a(61));
      }
      if (t.style != null && typeof t.style != "object") throw Error(a(62));
    }
  }
  function cn(e, t) {
    if (e.indexOf("-") === -1) return typeof t.is == "string";
    switch (e) {
      case "annotation-xml":
      case "color-profile":
      case "font-face":
      case "font-face-src":
      case "font-face-uri":
      case "font-face-format":
      case "font-face-name":
      case "missing-glyph":
        return !1;
      default:
        return !0;
    }
  }
  var Xt = null;
  function $t(e) {
    return e = e.target || e.srcElement || window, e.correspondingUseElement && (e = e.correspondingUseElement), e.nodeType === 3 ? e.parentNode : e;
  }
  var Hn = null, mt = null, qt = null;
  function lr(e) {
    if (e = rl(e)) {
      if (typeof Hn != "function") throw Error(a(280));
      var t = e.stateNode;
      t && (t = Hl(t), Hn(e.stateNode, e.type, t));
    }
  }
  function Or(e) {
    mt ? qt ? qt.push(e) : qt = [e] : mt = e;
  }
  function kl() {
    if (mt) {
      var e = mt, t = qt;
      if (qt = mt = null, lr(e), t) for (e = 0; e < t.length; e++) lr(t[e]);
    }
  }
  function Sl(e, t) {
    return e(t);
  }
  function O() {
  }
  var me = !1;
  function ae(e, t, n) {
    if (me) return e(t, n);
    me = !0;
    try {
      return Sl(e, t, n);
    } finally {
      me = !1, (mt !== null || qt !== null) && (O(), kl());
    }
  }
  function qe(e, t) {
    var n = e.stateNode;
    if (n === null) return null;
    var r = Hl(n);
    if (r === null) return null;
    n = r[t];
    e: switch (t) {
      case "onClick":
      case "onClickCapture":
      case "onDoubleClick":
      case "onDoubleClickCapture":
      case "onMouseDown":
      case "onMouseDownCapture":
      case "onMouseMove":
      case "onMouseMoveCapture":
      case "onMouseUp":
      case "onMouseUpCapture":
      case "onMouseEnter":
        (r = !r.disabled) || (e = e.type, r = !(e === "button" || e === "input" || e === "select" || e === "textarea")), e = !r;
        break e;
      default:
        e = !1;
    }
    if (e) return null;
    if (n && typeof n != "function") throw Error(a(231, t, typeof n));
    return n;
  }
  var Ae = !1;
  if (G) try {
    var rt = {};
    Object.defineProperty(rt, "passive", { get: function() {
      Ae = !0;
    } }), window.addEventListener("test", rt, rt), window.removeEventListener("test", rt, rt);
  } catch {
    Ae = !1;
  }
  function Nt(e, t, n, r, l, i, s, d, f) {
    var w = Array.prototype.slice.call(arguments, 3);
    try {
      t.apply(n, w);
    } catch (_) {
      this.onError(_);
    }
  }
  var ct = !1, Se = null, Ze = !1, Zt = null, kn = { onError: function(e) {
    ct = !0, Se = e;
  } };
  function Sn(e, t, n, r, l, i, s, d, f) {
    ct = !1, Se = null, Nt.apply(kn, arguments);
  }
  function ir(e, t, n, r, l, i, s, d, f) {
    if (Sn.apply(this, arguments), ct) {
      if (ct) {
        var w = Se;
        ct = !1, Se = null;
      } else throw Error(a(198));
      Ze || (Ze = !0, Zt = w);
    }
  }
  function vt(e) {
    var t = e, n = e;
    if (e.alternate) for (; t.return; ) t = t.return;
    else {
      e = t;
      do
        t = e, (t.flags & 4098) !== 0 && (n = t.return), e = t.return;
      while (e);
    }
    return t.tag === 3 ? n : null;
  }
  function sr(e) {
    if (e.tag === 13) {
      var t = e.memoizedState;
      if (t === null && (e = e.alternate, e !== null && (t = e.memoizedState)), t !== null) return t.dehydrated;
    }
    return null;
  }
  function or(e) {
    if (vt(e) !== e) throw Error(a(188));
  }
  function jl(e) {
    var t = e.alternate;
    if (!t) {
      if (t = vt(e), t === null) throw Error(a(188));
      return t !== e ? null : e;
    }
    for (var n = e, r = t; ; ) {
      var l = n.return;
      if (l === null) break;
      var i = l.alternate;
      if (i === null) {
        if (r = l.return, r !== null) {
          n = r;
          continue;
        }
        break;
      }
      if (l.child === i.child) {
        for (i = l.child; i; ) {
          if (i === n) return or(l), e;
          if (i === r) return or(l), t;
          i = i.sibling;
        }
        throw Error(a(188));
      }
      if (n.return !== r.return) n = l, r = i;
      else {
        for (var s = !1, d = l.child; d; ) {
          if (d === n) {
            s = !0, n = l, r = i;
            break;
          }
          if (d === r) {
            s = !0, r = l, n = i;
            break;
          }
          d = d.sibling;
        }
        if (!s) {
          for (d = i.child; d; ) {
            if (d === n) {
              s = !0, n = i, r = l;
              break;
            }
            if (d === r) {
              s = !0, r = i, n = l;
              break;
            }
            d = d.sibling;
          }
          if (!s) throw Error(a(189));
        }
      }
      if (n.alternate !== r) throw Error(a(190));
    }
    if (n.tag !== 3) throw Error(a(188));
    return n.stateNode.current === n ? e : t;
  }
  function Fr(e) {
    return e = jl(e), e !== null ? Ir(e) : null;
  }
  function Ir(e) {
    if (e.tag === 5 || e.tag === 6) return e;
    for (e = e.child; e !== null; ) {
      var t = Ir(e);
      if (t !== null) return t;
      e = e.sibling;
    }
    return null;
  }
  var Dr = m.unstable_scheduleCallback, Le = m.unstable_cancelCallback, yt = m.unstable_shouldYield, dn = m.unstable_requestPaint, Ve = m.unstable_now, Lc = m.unstable_getCurrentPriorityLevel, Di = m.unstable_ImmediatePriority, zo = m.unstable_UserBlockingPriority, El = m.unstable_NormalPriority, Pc = m.unstable_LowPriority, Ro = m.unstable_IdlePriority, Nl = null, Jt = null;
  function Tc(e) {
    if (Jt && typeof Jt.onCommitFiberRoot == "function") try {
      Jt.onCommitFiberRoot(Nl, e, void 0, (e.current.flags & 128) === 128);
    } catch {
    }
  }
  var Ut = Math.clz32 ? Math.clz32 : Oc, Mc = Math.log, Ac = Math.LN2;
  function Oc(e) {
    return e >>>= 0, e === 0 ? 32 : 31 - (Mc(e) / Ac | 0) | 0;
  }
  var _l = 64, Cl = 4194304;
  function $r(e) {
    switch (e & -e) {
      case 1:
        return 1;
      case 2:
        return 2;
      case 4:
        return 4;
      case 8:
        return 8;
      case 16:
        return 16;
      case 32:
        return 32;
      case 64:
      case 128:
      case 256:
      case 512:
      case 1024:
      case 2048:
      case 4096:
      case 8192:
      case 16384:
      case 32768:
      case 65536:
      case 131072:
      case 262144:
      case 524288:
      case 1048576:
      case 2097152:
        return e & 4194240;
      case 4194304:
      case 8388608:
      case 16777216:
      case 33554432:
      case 67108864:
        return e & 130023424;
      case 134217728:
        return 134217728;
      case 268435456:
        return 268435456;
      case 536870912:
        return 536870912;
      case 1073741824:
        return 1073741824;
      default:
        return e;
    }
  }
  function zl(e, t) {
    var n = e.pendingLanes;
    if (n === 0) return 0;
    var r = 0, l = e.suspendedLanes, i = e.pingedLanes, s = n & 268435455;
    if (s !== 0) {
      var d = s & ~l;
      d !== 0 ? r = $r(d) : (i &= s, i !== 0 && (r = $r(i)));
    } else s = n & ~l, s !== 0 ? r = $r(s) : i !== 0 && (r = $r(i));
    if (r === 0) return 0;
    if (t !== 0 && t !== r && (t & l) === 0 && (l = r & -r, i = t & -t, l >= i || l === 16 && (i & 4194240) !== 0)) return t;
    if ((r & 4) !== 0 && (r |= n & 16), t = e.entangledLanes, t !== 0) for (e = e.entanglements, t &= r; 0 < t; ) n = 31 - Ut(t), l = 1 << n, r |= e[n], t &= ~l;
    return r;
  }
  function Fc(e, t) {
    switch (e) {
      case 1:
      case 2:
      case 4:
        return t + 250;
      case 8:
      case 16:
      case 32:
      case 64:
      case 128:
      case 256:
      case 512:
      case 1024:
      case 2048:
      case 4096:
      case 8192:
      case 16384:
      case 32768:
      case 65536:
      case 131072:
      case 262144:
      case 524288:
      case 1048576:
      case 2097152:
        return t + 5e3;
      case 4194304:
      case 8388608:
      case 16777216:
      case 33554432:
      case 67108864:
        return -1;
      case 134217728:
      case 268435456:
      case 536870912:
      case 1073741824:
        return -1;
      default:
        return -1;
    }
  }
  function Ic(e, t) {
    for (var n = e.suspendedLanes, r = e.pingedLanes, l = e.expirationTimes, i = e.pendingLanes; 0 < i; ) {
      var s = 31 - Ut(i), d = 1 << s, f = l[s];
      f === -1 ? ((d & n) === 0 || (d & r) !== 0) && (l[s] = Fc(d, t)) : f <= t && (e.expiredLanes |= d), i &= ~d;
    }
  }
  function $i(e) {
    return e = e.pendingLanes & -1073741825, e !== 0 ? e : e & 1073741824 ? 1073741824 : 0;
  }
  function Lo() {
    var e = _l;
    return _l <<= 1, (_l & 4194240) === 0 && (_l = 64), e;
  }
  function qi(e) {
    for (var t = [], n = 0; 31 > n; n++) t.push(e);
    return t;
  }
  function qr(e, t, n) {
    e.pendingLanes |= t, t !== 536870912 && (e.suspendedLanes = 0, e.pingedLanes = 0), e = e.eventTimes, t = 31 - Ut(t), e[t] = n;
  }
  function Dc(e, t) {
    var n = e.pendingLanes & ~t;
    e.pendingLanes = t, e.suspendedLanes = 0, e.pingedLanes = 0, e.expiredLanes &= t, e.mutableReadLanes &= t, e.entangledLanes &= t, t = e.entanglements;
    var r = e.eventTimes;
    for (e = e.expirationTimes; 0 < n; ) {
      var l = 31 - Ut(n), i = 1 << l;
      t[l] = 0, r[l] = -1, e[l] = -1, n &= ~i;
    }
  }
  function Ui(e, t) {
    var n = e.entangledLanes |= t;
    for (e = e.entanglements; n; ) {
      var r = 31 - Ut(n), l = 1 << r;
      l & t | e[r] & t && (e[r] |= t), n &= ~l;
    }
  }
  var Pe = 0;
  function Po(e) {
    return e &= -e, 1 < e ? 4 < e ? (e & 268435455) !== 0 ? 16 : 536870912 : 4 : 1;
  }
  var To, Bi, Mo, Ao, Oo, Wi = !1, Rl = [], jn = null, En = null, Nn = null, Ur = /* @__PURE__ */ new Map(), Br = /* @__PURE__ */ new Map(), _n = [], $c = "mousedown mouseup touchcancel touchend touchstart auxclick dblclick pointercancel pointerdown pointerup dragend dragstart drop compositionend compositionstart keydown keypress keyup input textInput copy cut paste click change contextmenu reset submit".split(" ");
  function Fo(e, t) {
    switch (e) {
      case "focusin":
      case "focusout":
        jn = null;
        break;
      case "dragenter":
      case "dragleave":
        En = null;
        break;
      case "mouseover":
      case "mouseout":
        Nn = null;
        break;
      case "pointerover":
      case "pointerout":
        Ur.delete(t.pointerId);
        break;
      case "gotpointercapture":
      case "lostpointercapture":
        Br.delete(t.pointerId);
    }
  }
  function Wr(e, t, n, r, l, i) {
    return e === null || e.nativeEvent !== i ? (e = { blockedOn: t, domEventName: n, eventSystemFlags: r, nativeEvent: i, targetContainers: [l] }, t !== null && (t = rl(t), t !== null && Bi(t)), e) : (e.eventSystemFlags |= r, t = e.targetContainers, l !== null && t.indexOf(l) === -1 && t.push(l), e);
  }
  function qc(e, t, n, r, l) {
    switch (t) {
      case "focusin":
        return jn = Wr(jn, e, t, n, r, l), !0;
      case "dragenter":
        return En = Wr(En, e, t, n, r, l), !0;
      case "mouseover":
        return Nn = Wr(Nn, e, t, n, r, l), !0;
      case "pointerover":
        var i = l.pointerId;
        return Ur.set(i, Wr(Ur.get(i) || null, e, t, n, r, l)), !0;
      case "gotpointercapture":
        return i = l.pointerId, Br.set(i, Wr(Br.get(i) || null, e, t, n, r, l)), !0;
    }
    return !1;
  }
  function Io(e) {
    var t = Vn(e.target);
    if (t !== null) {
      var n = vt(t);
      if (n !== null) {
        if (t = n.tag, t === 13) {
          if (t = sr(n), t !== null) {
            e.blockedOn = t, Oo(e.priority, function() {
              Mo(n);
            });
            return;
          }
        } else if (t === 3 && n.stateNode.current.memoizedState.isDehydrated) {
          e.blockedOn = n.tag === 3 ? n.stateNode.containerInfo : null;
          return;
        }
      }
    }
    e.blockedOn = null;
  }
  function Ll(e) {
    if (e.blockedOn !== null) return !1;
    for (var t = e.targetContainers; 0 < t.length; ) {
      var n = Vi(e.domEventName, e.eventSystemFlags, t[0], e.nativeEvent);
      if (n === null) {
        n = e.nativeEvent;
        var r = new n.constructor(n.type, n);
        Xt = r, n.target.dispatchEvent(r), Xt = null;
      } else return t = rl(n), t !== null && Bi(t), e.blockedOn = n, !1;
      t.shift();
    }
    return !0;
  }
  function Do(e, t, n) {
    Ll(e) && n.delete(t);
  }
  function Uc() {
    Wi = !1, jn !== null && Ll(jn) && (jn = null), En !== null && Ll(En) && (En = null), Nn !== null && Ll(Nn) && (Nn = null), Ur.forEach(Do), Br.forEach(Do);
  }
  function Hr(e, t) {
    e.blockedOn === t && (e.blockedOn = null, Wi || (Wi = !0, m.unstable_scheduleCallback(m.unstable_NormalPriority, Uc)));
  }
  function Vr(e) {
    function t(l) {
      return Hr(l, e);
    }
    if (0 < Rl.length) {
      Hr(Rl[0], e);
      for (var n = 1; n < Rl.length; n++) {
        var r = Rl[n];
        r.blockedOn === e && (r.blockedOn = null);
      }
    }
    for (jn !== null && Hr(jn, e), En !== null && Hr(En, e), Nn !== null && Hr(Nn, e), Ur.forEach(t), Br.forEach(t), n = 0; n < _n.length; n++) r = _n[n], r.blockedOn === e && (r.blockedOn = null);
    for (; 0 < _n.length && (n = _n[0], n.blockedOn === null); ) Io(n), n.blockedOn === null && _n.shift();
  }
  var ur = ee.ReactCurrentBatchConfig, Pl = !0;
  function Bc(e, t, n, r) {
    var l = Pe, i = ur.transition;
    ur.transition = null;
    try {
      Pe = 1, Hi(e, t, n, r);
    } finally {
      Pe = l, ur.transition = i;
    }
  }
  function Wc(e, t, n, r) {
    var l = Pe, i = ur.transition;
    ur.transition = null;
    try {
      Pe = 4, Hi(e, t, n, r);
    } finally {
      Pe = l, ur.transition = i;
    }
  }
  function Hi(e, t, n, r) {
    if (Pl) {
      var l = Vi(e, t, n, r);
      if (l === null) us(e, t, r, Tl, n), Fo(e, r);
      else if (qc(l, e, t, n, r)) r.stopPropagation();
      else if (Fo(e, r), t & 4 && -1 < $c.indexOf(e)) {
        for (; l !== null; ) {
          var i = rl(l);
          if (i !== null && To(i), i = Vi(e, t, n, r), i === null && us(e, t, r, Tl, n), i === l) break;
          l = i;
        }
        l !== null && r.stopPropagation();
      } else us(e, t, r, null, n);
    }
  }
  var Tl = null;
  function Vi(e, t, n, r) {
    if (Tl = null, e = $t(r), e = Vn(e), e !== null) if (t = vt(e), t === null) e = null;
    else if (n = t.tag, n === 13) {
      if (e = sr(t), e !== null) return e;
      e = null;
    } else if (n === 3) {
      if (t.stateNode.current.memoizedState.isDehydrated) return t.tag === 3 ? t.stateNode.containerInfo : null;
      e = null;
    } else t !== e && (e = null);
    return Tl = e, null;
  }
  function $o(e) {
    switch (e) {
      case "cancel":
      case "click":
      case "close":
      case "contextmenu":
      case "copy":
      case "cut":
      case "auxclick":
      case "dblclick":
      case "dragend":
      case "dragstart":
      case "drop":
      case "focusin":
      case "focusout":
      case "input":
      case "invalid":
      case "keydown":
      case "keypress":
      case "keyup":
      case "mousedown":
      case "mouseup":
      case "paste":
      case "pause":
      case "play":
      case "pointercancel":
      case "pointerdown":
      case "pointerup":
      case "ratechange":
      case "reset":
      case "resize":
      case "seeked":
      case "submit":
      case "touchcancel":
      case "touchend":
      case "touchstart":
      case "volumechange":
      case "change":
      case "selectionchange":
      case "textInput":
      case "compositionstart":
      case "compositionend":
      case "compositionupdate":
      case "beforeblur":
      case "afterblur":
      case "beforeinput":
      case "blur":
      case "fullscreenchange":
      case "focus":
      case "hashchange":
      case "popstate":
      case "select":
      case "selectstart":
        return 1;
      case "drag":
      case "dragenter":
      case "dragexit":
      case "dragleave":
      case "dragover":
      case "mousemove":
      case "mouseout":
      case "mouseover":
      case "pointermove":
      case "pointerout":
      case "pointerover":
      case "scroll":
      case "toggle":
      case "touchmove":
      case "wheel":
      case "mouseenter":
      case "mouseleave":
      case "pointerenter":
      case "pointerleave":
        return 4;
      case "message":
        switch (Lc()) {
          case Di:
            return 1;
          case zo:
            return 4;
          case El:
          case Pc:
            return 16;
          case Ro:
            return 536870912;
          default:
            return 16;
        }
      default:
        return 16;
    }
  }
  var Cn = null, Qi = null, Ml = null;
  function qo() {
    if (Ml) return Ml;
    var e, t = Qi, n = t.length, r, l = "value" in Cn ? Cn.value : Cn.textContent, i = l.length;
    for (e = 0; e < n && t[e] === l[e]; e++) ;
    var s = n - e;
    for (r = 1; r <= s && t[n - r] === l[i - r]; r++) ;
    return Ml = l.slice(e, 1 < r ? 1 - r : void 0);
  }
  function Al(e) {
    var t = e.keyCode;
    return "charCode" in e ? (e = e.charCode, e === 0 && t === 13 && (e = 13)) : e = t, e === 10 && (e = 13), 32 <= e || e === 13 ? e : 0;
  }
  function Ol() {
    return !0;
  }
  function Uo() {
    return !1;
  }
  function _t(e) {
    function t(n, r, l, i, s) {
      this._reactName = n, this._targetInst = l, this.type = r, this.nativeEvent = i, this.target = s, this.currentTarget = null;
      for (var d in e) e.hasOwnProperty(d) && (n = e[d], this[d] = n ? n(i) : i[d]);
      return this.isDefaultPrevented = (i.defaultPrevented != null ? i.defaultPrevented : i.returnValue === !1) ? Ol : Uo, this.isPropagationStopped = Uo, this;
    }
    return M(t.prototype, { preventDefault: function() {
      this.defaultPrevented = !0;
      var n = this.nativeEvent;
      n && (n.preventDefault ? n.preventDefault() : typeof n.returnValue != "unknown" && (n.returnValue = !1), this.isDefaultPrevented = Ol);
    }, stopPropagation: function() {
      var n = this.nativeEvent;
      n && (n.stopPropagation ? n.stopPropagation() : typeof n.cancelBubble != "unknown" && (n.cancelBubble = !0), this.isPropagationStopped = Ol);
    }, persist: function() {
    }, isPersistent: Ol }), t;
  }
  var ar = { eventPhase: 0, bubbles: 0, cancelable: 0, timeStamp: function(e) {
    return e.timeStamp || Date.now();
  }, defaultPrevented: 0, isTrusted: 0 }, Ki = _t(ar), Qr = M({}, ar, { view: 0, detail: 0 }), Hc = _t(Qr), Gi, Yi, Kr, Fl = M({}, Qr, { screenX: 0, screenY: 0, clientX: 0, clientY: 0, pageX: 0, pageY: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, getModifierState: Zi, button: 0, buttons: 0, relatedTarget: function(e) {
    return e.relatedTarget === void 0 ? e.fromElement === e.srcElement ? e.toElement : e.fromElement : e.relatedTarget;
  }, movementX: function(e) {
    return "movementX" in e ? e.movementX : (e !== Kr && (Kr && e.type === "mousemove" ? (Gi = e.screenX - Kr.screenX, Yi = e.screenY - Kr.screenY) : Yi = Gi = 0, Kr = e), Gi);
  }, movementY: function(e) {
    return "movementY" in e ? e.movementY : Yi;
  } }), Bo = _t(Fl), Vc = M({}, Fl, { dataTransfer: 0 }), Qc = _t(Vc), Kc = M({}, Qr, { relatedTarget: 0 }), Xi = _t(Kc), Gc = M({}, ar, { animationName: 0, elapsedTime: 0, pseudoElement: 0 }), Yc = _t(Gc), Xc = M({}, ar, { clipboardData: function(e) {
    return "clipboardData" in e ? e.clipboardData : window.clipboardData;
  } }), Zc = _t(Xc), Jc = M({}, ar, { data: 0 }), Wo = _t(Jc), bc = {
    Esc: "Escape",
    Spacebar: " ",
    Left: "ArrowLeft",
    Up: "ArrowUp",
    Right: "ArrowRight",
    Down: "ArrowDown",
    Del: "Delete",
    Win: "OS",
    Menu: "ContextMenu",
    Apps: "ContextMenu",
    Scroll: "ScrollLock",
    MozPrintableKey: "Unidentified"
  }, ed = {
    8: "Backspace",
    9: "Tab",
    12: "Clear",
    13: "Enter",
    16: "Shift",
    17: "Control",
    18: "Alt",
    19: "Pause",
    20: "CapsLock",
    27: "Escape",
    32: " ",
    33: "PageUp",
    34: "PageDown",
    35: "End",
    36: "Home",
    37: "ArrowLeft",
    38: "ArrowUp",
    39: "ArrowRight",
    40: "ArrowDown",
    45: "Insert",
    46: "Delete",
    112: "F1",
    113: "F2",
    114: "F3",
    115: "F4",
    116: "F5",
    117: "F6",
    118: "F7",
    119: "F8",
    120: "F9",
    121: "F10",
    122: "F11",
    123: "F12",
    144: "NumLock",
    145: "ScrollLock",
    224: "Meta"
  }, td = { Alt: "altKey", Control: "ctrlKey", Meta: "metaKey", Shift: "shiftKey" };
  function nd(e) {
    var t = this.nativeEvent;
    return t.getModifierState ? t.getModifierState(e) : (e = td[e]) ? !!t[e] : !1;
  }
  function Zi() {
    return nd;
  }
  var rd = M({}, Qr, { key: function(e) {
    if (e.key) {
      var t = bc[e.key] || e.key;
      if (t !== "Unidentified") return t;
    }
    return e.type === "keypress" ? (e = Al(e), e === 13 ? "Enter" : String.fromCharCode(e)) : e.type === "keydown" || e.type === "keyup" ? ed[e.keyCode] || "Unidentified" : "";
  }, code: 0, location: 0, ctrlKey: 0, shiftKey: 0, altKey: 0, metaKey: 0, repeat: 0, locale: 0, getModifierState: Zi, charCode: function(e) {
    return e.type === "keypress" ? Al(e) : 0;
  }, keyCode: function(e) {
    return e.type === "keydown" || e.type === "keyup" ? e.keyCode : 0;
  }, which: function(e) {
    return e.type === "keypress" ? Al(e) : e.type === "keydown" || e.type === "keyup" ? e.keyCode : 0;
  } }), ld = _t(rd), id = M({}, Fl, { pointerId: 0, width: 0, height: 0, pressure: 0, tangentialPressure: 0, tiltX: 0, tiltY: 0, twist: 0, pointerType: 0, isPrimary: 0 }), Ho = _t(id), sd = M({}, Qr, { touches: 0, targetTouches: 0, changedTouches: 0, altKey: 0, metaKey: 0, ctrlKey: 0, shiftKey: 0, getModifierState: Zi }), od = _t(sd), ud = M({}, ar, { propertyName: 0, elapsedTime: 0, pseudoElement: 0 }), ad = _t(ud), cd = M({}, Fl, {
    deltaX: function(e) {
      return "deltaX" in e ? e.deltaX : "wheelDeltaX" in e ? -e.wheelDeltaX : 0;
    },
    deltaY: function(e) {
      return "deltaY" in e ? e.deltaY : "wheelDeltaY" in e ? -e.wheelDeltaY : "wheelDelta" in e ? -e.wheelDelta : 0;
    },
    deltaZ: 0,
    deltaMode: 0
  }), dd = _t(cd), fd = [9, 13, 27, 32], Ji = G && "CompositionEvent" in window, Gr = null;
  G && "documentMode" in document && (Gr = document.documentMode);
  var pd = G && "TextEvent" in window && !Gr, Vo = G && (!Ji || Gr && 8 < Gr && 11 >= Gr), Qo = " ", Ko = !1;
  function Go(e, t) {
    switch (e) {
      case "keyup":
        return fd.indexOf(t.keyCode) !== -1;
      case "keydown":
        return t.keyCode !== 229;
      case "keypress":
      case "mousedown":
      case "focusout":
        return !0;
      default:
        return !1;
    }
  }
  function Yo(e) {
    return e = e.detail, typeof e == "object" && "data" in e ? e.data : null;
  }
  var cr = !1;
  function hd(e, t) {
    switch (e) {
      case "compositionend":
        return Yo(t);
      case "keypress":
        return t.which !== 32 ? null : (Ko = !0, Qo);
      case "textInput":
        return e = t.data, e === Qo && Ko ? null : e;
      default:
        return null;
    }
  }
  function md(e, t) {
    if (cr) return e === "compositionend" || !Ji && Go(e, t) ? (e = qo(), Ml = Qi = Cn = null, cr = !1, e) : null;
    switch (e) {
      case "paste":
        return null;
      case "keypress":
        if (!(t.ctrlKey || t.altKey || t.metaKey) || t.ctrlKey && t.altKey) {
          if (t.char && 1 < t.char.length) return t.char;
          if (t.which) return String.fromCharCode(t.which);
        }
        return null;
      case "compositionend":
        return Vo && t.locale !== "ko" ? null : t.data;
      default:
        return null;
    }
  }
  var vd = { color: !0, date: !0, datetime: !0, "datetime-local": !0, email: !0, month: !0, number: !0, password: !0, range: !0, search: !0, tel: !0, text: !0, time: !0, url: !0, week: !0 };
  function Xo(e) {
    var t = e && e.nodeName && e.nodeName.toLowerCase();
    return t === "input" ? !!vd[e.type] : t === "textarea";
  }
  function Zo(e, t, n, r) {
    Or(r), t = Ul(t, "onChange"), 0 < t.length && (n = new Ki("onChange", "change", null, n, r), e.push({ event: n, listeners: t }));
  }
  var Yr = null, Xr = null;
  function yd(e) {
    mu(e, 0);
  }
  function Il(e) {
    var t = mr(e);
    if (ye(t)) return e;
  }
  function gd(e, t) {
    if (e === "change") return t;
  }
  var Jo = !1;
  if (G) {
    var bi;
    if (G) {
      var es = "oninput" in document;
      if (!es) {
        var bo = document.createElement("div");
        bo.setAttribute("oninput", "return;"), es = typeof bo.oninput == "function";
      }
      bi = es;
    } else bi = !1;
    Jo = bi && (!document.documentMode || 9 < document.documentMode);
  }
  function eu() {
    Yr && (Yr.detachEvent("onpropertychange", tu), Xr = Yr = null);
  }
  function tu(e) {
    if (e.propertyName === "value" && Il(Xr)) {
      var t = [];
      Zo(t, Xr, e, $t(e)), ae(yd, t);
    }
  }
  function wd(e, t, n) {
    e === "focusin" ? (eu(), Yr = t, Xr = n, Yr.attachEvent("onpropertychange", tu)) : e === "focusout" && eu();
  }
  function xd(e) {
    if (e === "selectionchange" || e === "keyup" || e === "keydown") return Il(Xr);
  }
  function kd(e, t) {
    if (e === "click") return Il(t);
  }
  function Sd(e, t) {
    if (e === "input" || e === "change") return Il(t);
  }
  function jd(e, t) {
    return e === t && (e !== 0 || 1 / e === 1 / t) || e !== e && t !== t;
  }
  var Bt = typeof Object.is == "function" ? Object.is : jd;
  function Zr(e, t) {
    if (Bt(e, t)) return !0;
    if (typeof e != "object" || e === null || typeof t != "object" || t === null) return !1;
    var n = Object.keys(e), r = Object.keys(t);
    if (n.length !== r.length) return !1;
    for (r = 0; r < n.length; r++) {
      var l = n[r];
      if (!A.call(t, l) || !Bt(e[l], t[l])) return !1;
    }
    return !0;
  }
  function nu(e) {
    for (; e && e.firstChild; ) e = e.firstChild;
    return e;
  }
  function ru(e, t) {
    var n = nu(e);
    e = 0;
    for (var r; n; ) {
      if (n.nodeType === 3) {
        if (r = e + n.textContent.length, e <= t && r >= t) return { node: n, offset: t - e };
        e = r;
      }
      e: {
        for (; n; ) {
          if (n.nextSibling) {
            n = n.nextSibling;
            break e;
          }
          n = n.parentNode;
        }
        n = void 0;
      }
      n = nu(n);
    }
  }
  function lu(e, t) {
    return e && t ? e === t ? !0 : e && e.nodeType === 3 ? !1 : t && t.nodeType === 3 ? lu(e, t.parentNode) : "contains" in e ? e.contains(t) : e.compareDocumentPosition ? !!(e.compareDocumentPosition(t) & 16) : !1 : !1;
  }
  function iu() {
    for (var e = window, t = Me(); t instanceof e.HTMLIFrameElement; ) {
      try {
        var n = typeof t.contentWindow.location.href == "string";
      } catch {
        n = !1;
      }
      if (n) e = t.contentWindow;
      else break;
      t = Me(e.document);
    }
    return t;
  }
  function ts(e) {
    var t = e && e.nodeName && e.nodeName.toLowerCase();
    return t && (t === "input" && (e.type === "text" || e.type === "search" || e.type === "tel" || e.type === "url" || e.type === "password") || t === "textarea" || e.contentEditable === "true");
  }
  function Ed(e) {
    var t = iu(), n = e.focusedElem, r = e.selectionRange;
    if (t !== n && n && n.ownerDocument && lu(n.ownerDocument.documentElement, n)) {
      if (r !== null && ts(n)) {
        if (t = r.start, e = r.end, e === void 0 && (e = t), "selectionStart" in n) n.selectionStart = t, n.selectionEnd = Math.min(e, n.value.length);
        else if (e = (t = n.ownerDocument || document) && t.defaultView || window, e.getSelection) {
          e = e.getSelection();
          var l = n.textContent.length, i = Math.min(r.start, l);
          r = r.end === void 0 ? i : Math.min(r.end, l), !e.extend && i > r && (l = r, r = i, i = l), l = ru(n, i);
          var s = ru(
            n,
            r
          );
          l && s && (e.rangeCount !== 1 || e.anchorNode !== l.node || e.anchorOffset !== l.offset || e.focusNode !== s.node || e.focusOffset !== s.offset) && (t = t.createRange(), t.setStart(l.node, l.offset), e.removeAllRanges(), i > r ? (e.addRange(t), e.extend(s.node, s.offset)) : (t.setEnd(s.node, s.offset), e.addRange(t)));
        }
      }
      for (t = [], e = n; e = e.parentNode; ) e.nodeType === 1 && t.push({ element: e, left: e.scrollLeft, top: e.scrollTop });
      for (typeof n.focus == "function" && n.focus(), n = 0; n < t.length; n++) e = t[n], e.element.scrollLeft = e.left, e.element.scrollTop = e.top;
    }
  }
  var Nd = G && "documentMode" in document && 11 >= document.documentMode, dr = null, ns = null, Jr = null, rs = !1;
  function su(e, t, n) {
    var r = n.window === n ? n.document : n.nodeType === 9 ? n : n.ownerDocument;
    rs || dr == null || dr !== Me(r) || (r = dr, "selectionStart" in r && ts(r) ? r = { start: r.selectionStart, end: r.selectionEnd } : (r = (r.ownerDocument && r.ownerDocument.defaultView || window).getSelection(), r = { anchorNode: r.anchorNode, anchorOffset: r.anchorOffset, focusNode: r.focusNode, focusOffset: r.focusOffset }), Jr && Zr(Jr, r) || (Jr = r, r = Ul(ns, "onSelect"), 0 < r.length && (t = new Ki("onSelect", "select", null, t, n), e.push({ event: t, listeners: r }), t.target = dr)));
  }
  function Dl(e, t) {
    var n = {};
    return n[e.toLowerCase()] = t.toLowerCase(), n["Webkit" + e] = "webkit" + t, n["Moz" + e] = "moz" + t, n;
  }
  var fr = { animationend: Dl("Animation", "AnimationEnd"), animationiteration: Dl("Animation", "AnimationIteration"), animationstart: Dl("Animation", "AnimationStart"), transitionend: Dl("Transition", "TransitionEnd") }, ls = {}, ou = {};
  G && (ou = document.createElement("div").style, "AnimationEvent" in window || (delete fr.animationend.animation, delete fr.animationiteration.animation, delete fr.animationstart.animation), "TransitionEvent" in window || delete fr.transitionend.transition);
  function $l(e) {
    if (ls[e]) return ls[e];
    if (!fr[e]) return e;
    var t = fr[e], n;
    for (n in t) if (t.hasOwnProperty(n) && n in ou) return ls[e] = t[n];
    return e;
  }
  var uu = $l("animationend"), au = $l("animationiteration"), cu = $l("animationstart"), du = $l("transitionend"), fu = /* @__PURE__ */ new Map(), pu = "abort auxClick cancel canPlay canPlayThrough click close contextMenu copy cut drag dragEnd dragEnter dragExit dragLeave dragOver dragStart drop durationChange emptied encrypted ended error gotPointerCapture input invalid keyDown keyPress keyUp load loadedData loadedMetadata loadStart lostPointerCapture mouseDown mouseMove mouseOut mouseOver mouseUp paste pause play playing pointerCancel pointerDown pointerMove pointerOut pointerOver pointerUp progress rateChange reset resize seeked seeking stalled submit suspend timeUpdate touchCancel touchEnd touchStart volumeChange scroll toggle touchMove waiting wheel".split(" ");
  function zn(e, t) {
    fu.set(e, t), j(t, [e]);
  }
  for (var is = 0; is < pu.length; is++) {
    var ss = pu[is], _d = ss.toLowerCase(), Cd = ss[0].toUpperCase() + ss.slice(1);
    zn(_d, "on" + Cd);
  }
  zn(uu, "onAnimationEnd"), zn(au, "onAnimationIteration"), zn(cu, "onAnimationStart"), zn("dblclick", "onDoubleClick"), zn("focusin", "onFocus"), zn("focusout", "onBlur"), zn(du, "onTransitionEnd"), F("onMouseEnter", ["mouseout", "mouseover"]), F("onMouseLeave", ["mouseout", "mouseover"]), F("onPointerEnter", ["pointerout", "pointerover"]), F("onPointerLeave", ["pointerout", "pointerover"]), j("onChange", "change click focusin focusout input keydown keyup selectionchange".split(" ")), j("onSelect", "focusout contextmenu dragend focusin keydown keyup mousedown mouseup selectionchange".split(" ")), j("onBeforeInput", ["compositionend", "keypress", "textInput", "paste"]), j("onCompositionEnd", "compositionend focusout keydown keypress keyup mousedown".split(" ")), j("onCompositionStart", "compositionstart focusout keydown keypress keyup mousedown".split(" ")), j("onCompositionUpdate", "compositionupdate focusout keydown keypress keyup mousedown".split(" "));
  var br = "abort canplay canplaythrough durationchange emptied encrypted ended error loadeddata loadedmetadata loadstart pause play playing progress ratechange resize seeked seeking stalled suspend timeupdate volumechange waiting".split(" "), zd = new Set("cancel close invalid load scroll toggle".split(" ").concat(br));
  function hu(e, t, n) {
    var r = e.type || "unknown-event";
    e.currentTarget = n, ir(r, t, void 0, e), e.currentTarget = null;
  }
  function mu(e, t) {
    t = (t & 4) !== 0;
    for (var n = 0; n < e.length; n++) {
      var r = e[n], l = r.event;
      r = r.listeners;
      e: {
        var i = void 0;
        if (t) for (var s = r.length - 1; 0 <= s; s--) {
          var d = r[s], f = d.instance, w = d.currentTarget;
          if (d = d.listener, f !== i && l.isPropagationStopped()) break e;
          hu(l, d, w), i = f;
        }
        else for (s = 0; s < r.length; s++) {
          if (d = r[s], f = d.instance, w = d.currentTarget, d = d.listener, f !== i && l.isPropagationStopped()) break e;
          hu(l, d, w), i = f;
        }
      }
    }
    if (Ze) throw e = Zt, Ze = !1, Zt = null, e;
  }
  function De(e, t) {
    var n = t[hs];
    n === void 0 && (n = t[hs] = /* @__PURE__ */ new Set());
    var r = e + "__bubble";
    n.has(r) || (vu(t, e, 2, !1), n.add(r));
  }
  function os(e, t, n) {
    var r = 0;
    t && (r |= 4), vu(n, e, r, t);
  }
  var ql = "_reactListening" + Math.random().toString(36).slice(2);
  function el(e) {
    if (!e[ql]) {
      e[ql] = !0, x.forEach(function(n) {
        n !== "selectionchange" && (zd.has(n) || os(n, !1, e), os(n, !0, e));
      });
      var t = e.nodeType === 9 ? e : e.ownerDocument;
      t === null || t[ql] || (t[ql] = !0, os("selectionchange", !1, t));
    }
  }
  function vu(e, t, n, r) {
    switch ($o(t)) {
      case 1:
        var l = Bc;
        break;
      case 4:
        l = Wc;
        break;
      default:
        l = Hi;
    }
    n = l.bind(null, t, n, e), l = void 0, !Ae || t !== "touchstart" && t !== "touchmove" && t !== "wheel" || (l = !0), r ? l !== void 0 ? e.addEventListener(t, n, { capture: !0, passive: l }) : e.addEventListener(t, n, !0) : l !== void 0 ? e.addEventListener(t, n, { passive: l }) : e.addEventListener(t, n, !1);
  }
  function us(e, t, n, r, l) {
    var i = r;
    if ((t & 1) === 0 && (t & 2) === 0 && r !== null) e: for (; ; ) {
      if (r === null) return;
      var s = r.tag;
      if (s === 3 || s === 4) {
        var d = r.stateNode.containerInfo;
        if (d === l || d.nodeType === 8 && d.parentNode === l) break;
        if (s === 4) for (s = r.return; s !== null; ) {
          var f = s.tag;
          if ((f === 3 || f === 4) && (f = s.stateNode.containerInfo, f === l || f.nodeType === 8 && f.parentNode === l)) return;
          s = s.return;
        }
        for (; d !== null; ) {
          if (s = Vn(d), s === null) return;
          if (f = s.tag, f === 5 || f === 6) {
            r = i = s;
            continue e;
          }
          d = d.parentNode;
        }
      }
      r = r.return;
    }
    ae(function() {
      var w = i, _ = $t(n), z = [];
      e: {
        var N = fu.get(e);
        if (N !== void 0) {
          var $ = Ki, U = e;
          switch (e) {
            case "keypress":
              if (Al(n) === 0) break e;
            case "keydown":
            case "keyup":
              $ = ld;
              break;
            case "focusin":
              U = "focus", $ = Xi;
              break;
            case "focusout":
              U = "blur", $ = Xi;
              break;
            case "beforeblur":
            case "afterblur":
              $ = Xi;
              break;
            case "click":
              if (n.button === 2) break e;
            case "auxclick":
            case "dblclick":
            case "mousedown":
            case "mousemove":
            case "mouseup":
            case "mouseout":
            case "mouseover":
            case "contextmenu":
              $ = Bo;
              break;
            case "drag":
            case "dragend":
            case "dragenter":
            case "dragexit":
            case "dragleave":
            case "dragover":
            case "dragstart":
            case "drop":
              $ = Qc;
              break;
            case "touchcancel":
            case "touchend":
            case "touchmove":
            case "touchstart":
              $ = od;
              break;
            case uu:
            case au:
            case cu:
              $ = Yc;
              break;
            case du:
              $ = ad;
              break;
            case "scroll":
              $ = Hc;
              break;
            case "wheel":
              $ = dd;
              break;
            case "copy":
            case "cut":
            case "paste":
              $ = Zc;
              break;
            case "gotpointercapture":
            case "lostpointercapture":
            case "pointercancel":
            case "pointerdown":
            case "pointermove":
            case "pointerout":
            case "pointerover":
            case "pointerup":
              $ = Ho;
          }
          var W = (t & 4) !== 0, Qe = !W && e === "scroll", v = W ? N !== null ? N + "Capture" : null : N;
          W = [];
          for (var h = w, g; h !== null; ) {
            g = h;
            var R = g.stateNode;
            if (g.tag === 5 && R !== null && (g = R, v !== null && (R = qe(h, v), R != null && W.push(tl(h, R, g)))), Qe) break;
            h = h.return;
          }
          0 < W.length && (N = new $(N, U, null, n, _), z.push({ event: N, listeners: W }));
        }
      }
      if ((t & 7) === 0) {
        e: {
          if (N = e === "mouseover" || e === "pointerover", $ = e === "mouseout" || e === "pointerout", N && n !== Xt && (U = n.relatedTarget || n.fromElement) && (Vn(U) || U[fn])) break e;
          if (($ || N) && (N = _.window === _ ? _ : (N = _.ownerDocument) ? N.defaultView || N.parentWindow : window, $ ? (U = n.relatedTarget || n.toElement, $ = w, U = U ? Vn(U) : null, U !== null && (Qe = vt(U), U !== Qe || U.tag !== 5 && U.tag !== 6) && (U = null)) : ($ = null, U = w), $ !== U)) {
            if (W = Bo, R = "onMouseLeave", v = "onMouseEnter", h = "mouse", (e === "pointerout" || e === "pointerover") && (W = Ho, R = "onPointerLeave", v = "onPointerEnter", h = "pointer"), Qe = $ == null ? N : mr($), g = U == null ? N : mr(U), N = new W(R, h + "leave", $, n, _), N.target = Qe, N.relatedTarget = g, R = null, Vn(_) === w && (W = new W(v, h + "enter", U, n, _), W.target = g, W.relatedTarget = Qe, R = W), Qe = R, $ && U) t: {
              for (W = $, v = U, h = 0, g = W; g; g = pr(g)) h++;
              for (g = 0, R = v; R; R = pr(R)) g++;
              for (; 0 < h - g; ) W = pr(W), h--;
              for (; 0 < g - h; ) v = pr(v), g--;
              for (; h--; ) {
                if (W === v || v !== null && W === v.alternate) break t;
                W = pr(W), v = pr(v);
              }
              W = null;
            }
            else W = null;
            $ !== null && yu(z, N, $, W, !1), U !== null && Qe !== null && yu(z, Qe, U, W, !0);
          }
        }
        e: {
          if (N = w ? mr(w) : window, $ = N.nodeName && N.nodeName.toLowerCase(), $ === "select" || $ === "input" && N.type === "file") var Q = gd;
          else if (Xo(N)) if (Jo) Q = Sd;
          else {
            Q = xd;
            var le = wd;
          }
          else ($ = N.nodeName) && $.toLowerCase() === "input" && (N.type === "checkbox" || N.type === "radio") && (Q = kd);
          if (Q && (Q = Q(e, w))) {
            Zo(z, Q, n, _);
            break e;
          }
          le && le(e, N, w), e === "focusout" && (le = N._wrapperState) && le.controlled && N.type === "number" && Fe(N, "number", N.value);
        }
        switch (le = w ? mr(w) : window, e) {
          case "focusin":
            (Xo(le) || le.contentEditable === "true") && (dr = le, ns = w, Jr = null);
            break;
          case "focusout":
            Jr = ns = dr = null;
            break;
          case "mousedown":
            rs = !0;
            break;
          case "contextmenu":
          case "mouseup":
          case "dragend":
            rs = !1, su(z, n, _);
            break;
          case "selectionchange":
            if (Nd) break;
          case "keydown":
          case "keyup":
            su(z, n, _);
        }
        var ie;
        if (Ji) e: {
          switch (e) {
            case "compositionstart":
              var oe = "onCompositionStart";
              break e;
            case "compositionend":
              oe = "onCompositionEnd";
              break e;
            case "compositionupdate":
              oe = "onCompositionUpdate";
              break e;
          }
          oe = void 0;
        }
        else cr ? Go(e, n) && (oe = "onCompositionEnd") : e === "keydown" && n.keyCode === 229 && (oe = "onCompositionStart");
        oe && (Vo && n.locale !== "ko" && (cr || oe !== "onCompositionStart" ? oe === "onCompositionEnd" && cr && (ie = qo()) : (Cn = _, Qi = "value" in Cn ? Cn.value : Cn.textContent, cr = !0)), le = Ul(w, oe), 0 < le.length && (oe = new Wo(oe, e, null, n, _), z.push({ event: oe, listeners: le }), ie ? oe.data = ie : (ie = Yo(n), ie !== null && (oe.data = ie)))), (ie = pd ? hd(e, n) : md(e, n)) && (w = Ul(w, "onBeforeInput"), 0 < w.length && (_ = new Wo("onBeforeInput", "beforeinput", null, n, _), z.push({ event: _, listeners: w }), _.data = ie));
      }
      mu(z, t);
    });
  }
  function tl(e, t, n) {
    return { instance: e, listener: t, currentTarget: n };
  }
  function Ul(e, t) {
    for (var n = t + "Capture", r = []; e !== null; ) {
      var l = e, i = l.stateNode;
      l.tag === 5 && i !== null && (l = i, i = qe(e, n), i != null && r.unshift(tl(e, i, l)), i = qe(e, t), i != null && r.push(tl(e, i, l))), e = e.return;
    }
    return r;
  }
  function pr(e) {
    if (e === null) return null;
    do
      e = e.return;
    while (e && e.tag !== 5);
    return e || null;
  }
  function yu(e, t, n, r, l) {
    for (var i = t._reactName, s = []; n !== null && n !== r; ) {
      var d = n, f = d.alternate, w = d.stateNode;
      if (f !== null && f === r) break;
      d.tag === 5 && w !== null && (d = w, l ? (f = qe(n, i), f != null && s.unshift(tl(n, f, d))) : l || (f = qe(n, i), f != null && s.push(tl(n, f, d)))), n = n.return;
    }
    s.length !== 0 && e.push({ event: t, listeners: s });
  }
  var Rd = /\r\n?/g, Ld = /\u0000|\uFFFD/g;
  function gu(e) {
    return (typeof e == "string" ? e : "" + e).replace(Rd, `
`).replace(Ld, "");
  }
  function Bl(e, t, n) {
    if (t = gu(t), gu(e) !== t && n) throw Error(a(425));
  }
  function Wl() {
  }
  var as = null, cs = null;
  function ds(e, t) {
    return e === "textarea" || e === "noscript" || typeof t.children == "string" || typeof t.children == "number" || typeof t.dangerouslySetInnerHTML == "object" && t.dangerouslySetInnerHTML !== null && t.dangerouslySetInnerHTML.__html != null;
  }
  var fs = typeof setTimeout == "function" ? setTimeout : void 0, Pd = typeof clearTimeout == "function" ? clearTimeout : void 0, wu = typeof Promise == "function" ? Promise : void 0, Td = typeof queueMicrotask == "function" ? queueMicrotask : typeof wu < "u" ? function(e) {
    return wu.resolve(null).then(e).catch(Md);
  } : fs;
  function Md(e) {
    setTimeout(function() {
      throw e;
    });
  }
  function ps(e, t) {
    var n = t, r = 0;
    do {
      var l = n.nextSibling;
      if (e.removeChild(n), l && l.nodeType === 8) if (n = l.data, n === "/$") {
        if (r === 0) {
          e.removeChild(l), Vr(t);
          return;
        }
        r--;
      } else n !== "$" && n !== "$?" && n !== "$!" || r++;
      n = l;
    } while (n);
    Vr(t);
  }
  function Rn(e) {
    for (; e != null; e = e.nextSibling) {
      var t = e.nodeType;
      if (t === 1 || t === 3) break;
      if (t === 8) {
        if (t = e.data, t === "$" || t === "$!" || t === "$?") break;
        if (t === "/$") return null;
      }
    }
    return e;
  }
  function xu(e) {
    e = e.previousSibling;
    for (var t = 0; e; ) {
      if (e.nodeType === 8) {
        var n = e.data;
        if (n === "$" || n === "$!" || n === "$?") {
          if (t === 0) return e;
          t--;
        } else n === "/$" && t++;
      }
      e = e.previousSibling;
    }
    return null;
  }
  var hr = Math.random().toString(36).slice(2), bt = "__reactFiber$" + hr, nl = "__reactProps$" + hr, fn = "__reactContainer$" + hr, hs = "__reactEvents$" + hr, Ad = "__reactListeners$" + hr, Od = "__reactHandles$" + hr;
  function Vn(e) {
    var t = e[bt];
    if (t) return t;
    for (var n = e.parentNode; n; ) {
      if (t = n[fn] || n[bt]) {
        if (n = t.alternate, t.child !== null || n !== null && n.child !== null) for (e = xu(e); e !== null; ) {
          if (n = e[bt]) return n;
          e = xu(e);
        }
        return t;
      }
      e = n, n = e.parentNode;
    }
    return null;
  }
  function rl(e) {
    return e = e[bt] || e[fn], !e || e.tag !== 5 && e.tag !== 6 && e.tag !== 13 && e.tag !== 3 ? null : e;
  }
  function mr(e) {
    if (e.tag === 5 || e.tag === 6) return e.stateNode;
    throw Error(a(33));
  }
  function Hl(e) {
    return e[nl] || null;
  }
  var ms = [], vr = -1;
  function Ln(e) {
    return { current: e };
  }
  function $e(e) {
    0 > vr || (e.current = ms[vr], ms[vr] = null, vr--);
  }
  function Ie(e, t) {
    vr++, ms[vr] = e.current, e.current = t;
  }
  var Pn = {}, st = Ln(Pn), gt = Ln(!1), Qn = Pn;
  function yr(e, t) {
    var n = e.type.contextTypes;
    if (!n) return Pn;
    var r = e.stateNode;
    if (r && r.__reactInternalMemoizedUnmaskedChildContext === t) return r.__reactInternalMemoizedMaskedChildContext;
    var l = {}, i;
    for (i in n) l[i] = t[i];
    return r && (e = e.stateNode, e.__reactInternalMemoizedUnmaskedChildContext = t, e.__reactInternalMemoizedMaskedChildContext = l), l;
  }
  function wt(e) {
    return e = e.childContextTypes, e != null;
  }
  function Vl() {
    $e(gt), $e(st);
  }
  function ku(e, t, n) {
    if (st.current !== Pn) throw Error(a(168));
    Ie(st, t), Ie(gt, n);
  }
  function Su(e, t, n) {
    var r = e.stateNode;
    if (t = t.childContextTypes, typeof r.getChildContext != "function") return n;
    r = r.getChildContext();
    for (var l in r) if (!(l in t)) throw Error(a(108, K(e) || "Unknown", l));
    return M({}, n, r);
  }
  function Ql(e) {
    return e = (e = e.stateNode) && e.__reactInternalMemoizedMergedChildContext || Pn, Qn = st.current, Ie(st, e), Ie(gt, gt.current), !0;
  }
  function ju(e, t, n) {
    var r = e.stateNode;
    if (!r) throw Error(a(169));
    n ? (e = Su(e, t, Qn), r.__reactInternalMemoizedMergedChildContext = e, $e(gt), $e(st), Ie(st, e)) : $e(gt), Ie(gt, n);
  }
  var pn = null, Kl = !1, vs = !1;
  function Eu(e) {
    pn === null ? pn = [e] : pn.push(e);
  }
  function Fd(e) {
    Kl = !0, Eu(e);
  }
  function Tn() {
    if (!vs && pn !== null) {
      vs = !0;
      var e = 0, t = Pe;
      try {
        var n = pn;
        for (Pe = 1; e < n.length; e++) {
          var r = n[e];
          do
            r = r(!0);
          while (r !== null);
        }
        pn = null, Kl = !1;
      } catch (l) {
        throw pn !== null && (pn = pn.slice(e + 1)), Dr(Di, Tn), l;
      } finally {
        Pe = t, vs = !1;
      }
    }
    return null;
  }
  var gr = [], wr = 0, Gl = null, Yl = 0, Lt = [], Pt = 0, Kn = null, hn = 1, mn = "";
  function Gn(e, t) {
    gr[wr++] = Yl, gr[wr++] = Gl, Gl = e, Yl = t;
  }
  function Nu(e, t, n) {
    Lt[Pt++] = hn, Lt[Pt++] = mn, Lt[Pt++] = Kn, Kn = e;
    var r = hn;
    e = mn;
    var l = 32 - Ut(r) - 1;
    r &= ~(1 << l), n += 1;
    var i = 32 - Ut(t) + l;
    if (30 < i) {
      var s = l - l % 5;
      i = (r & (1 << s) - 1).toString(32), r >>= s, l -= s, hn = 1 << 32 - Ut(t) + l | n << l | r, mn = i + e;
    } else hn = 1 << i | n << l | r, mn = e;
  }
  function ys(e) {
    e.return !== null && (Gn(e, 1), Nu(e, 1, 0));
  }
  function gs(e) {
    for (; e === Gl; ) Gl = gr[--wr], gr[wr] = null, Yl = gr[--wr], gr[wr] = null;
    for (; e === Kn; ) Kn = Lt[--Pt], Lt[Pt] = null, mn = Lt[--Pt], Lt[Pt] = null, hn = Lt[--Pt], Lt[Pt] = null;
  }
  var Ct = null, zt = null, Ue = !1, Wt = null;
  function _u(e, t) {
    var n = Ot(5, null, null, 0);
    n.elementType = "DELETED", n.stateNode = t, n.return = e, t = e.deletions, t === null ? (e.deletions = [n], e.flags |= 16) : t.push(n);
  }
  function Cu(e, t) {
    switch (e.tag) {
      case 5:
        var n = e.type;
        return t = t.nodeType !== 1 || n.toLowerCase() !== t.nodeName.toLowerCase() ? null : t, t !== null ? (e.stateNode = t, Ct = e, zt = Rn(t.firstChild), !0) : !1;
      case 6:
        return t = e.pendingProps === "" || t.nodeType !== 3 ? null : t, t !== null ? (e.stateNode = t, Ct = e, zt = null, !0) : !1;
      case 13:
        return t = t.nodeType !== 8 ? null : t, t !== null ? (n = Kn !== null ? { id: hn, overflow: mn } : null, e.memoizedState = { dehydrated: t, treeContext: n, retryLane: 1073741824 }, n = Ot(18, null, null, 0), n.stateNode = t, n.return = e, e.child = n, Ct = e, zt = null, !0) : !1;
      default:
        return !1;
    }
  }
  function ws(e) {
    return (e.mode & 1) !== 0 && (e.flags & 128) === 0;
  }
  function xs(e) {
    if (Ue) {
      var t = zt;
      if (t) {
        var n = t;
        if (!Cu(e, t)) {
          if (ws(e)) throw Error(a(418));
          t = Rn(n.nextSibling);
          var r = Ct;
          t && Cu(e, t) ? _u(r, n) : (e.flags = e.flags & -4097 | 2, Ue = !1, Ct = e);
        }
      } else {
        if (ws(e)) throw Error(a(418));
        e.flags = e.flags & -4097 | 2, Ue = !1, Ct = e;
      }
    }
  }
  function zu(e) {
    for (e = e.return; e !== null && e.tag !== 5 && e.tag !== 3 && e.tag !== 13; ) e = e.return;
    Ct = e;
  }
  function Xl(e) {
    if (e !== Ct) return !1;
    if (!Ue) return zu(e), Ue = !0, !1;
    var t;
    if ((t = e.tag !== 3) && !(t = e.tag !== 5) && (t = e.type, t = t !== "head" && t !== "body" && !ds(e.type, e.memoizedProps)), t && (t = zt)) {
      if (ws(e)) throw Ru(), Error(a(418));
      for (; t; ) _u(e, t), t = Rn(t.nextSibling);
    }
    if (zu(e), e.tag === 13) {
      if (e = e.memoizedState, e = e !== null ? e.dehydrated : null, !e) throw Error(a(317));
      e: {
        for (e = e.nextSibling, t = 0; e; ) {
          if (e.nodeType === 8) {
            var n = e.data;
            if (n === "/$") {
              if (t === 0) {
                zt = Rn(e.nextSibling);
                break e;
              }
              t--;
            } else n !== "$" && n !== "$!" && n !== "$?" || t++;
          }
          e = e.nextSibling;
        }
        zt = null;
      }
    } else zt = Ct ? Rn(e.stateNode.nextSibling) : null;
    return !0;
  }
  function Ru() {
    for (var e = zt; e; ) e = Rn(e.nextSibling);
  }
  function xr() {
    zt = Ct = null, Ue = !1;
  }
  function ks(e) {
    Wt === null ? Wt = [e] : Wt.push(e);
  }
  var Id = ee.ReactCurrentBatchConfig;
  function ll(e, t, n) {
    if (e = n.ref, e !== null && typeof e != "function" && typeof e != "object") {
      if (n._owner) {
        if (n = n._owner, n) {
          if (n.tag !== 1) throw Error(a(309));
          var r = n.stateNode;
        }
        if (!r) throw Error(a(147, e));
        var l = r, i = "" + e;
        return t !== null && t.ref !== null && typeof t.ref == "function" && t.ref._stringRef === i ? t.ref : (t = function(s) {
          var d = l.refs;
          s === null ? delete d[i] : d[i] = s;
        }, t._stringRef = i, t);
      }
      if (typeof e != "string") throw Error(a(284));
      if (!n._owner) throw Error(a(290, e));
    }
    return e;
  }
  function Zl(e, t) {
    throw e = Object.prototype.toString.call(t), Error(a(31, e === "[object Object]" ? "object with keys {" + Object.keys(t).join(", ") + "}" : e));
  }
  function Lu(e) {
    var t = e._init;
    return t(e._payload);
  }
  function Pu(e) {
    function t(v, h) {
      if (e) {
        var g = v.deletions;
        g === null ? (v.deletions = [h], v.flags |= 16) : g.push(h);
      }
    }
    function n(v, h) {
      if (!e) return null;
      for (; h !== null; ) t(v, h), h = h.sibling;
      return null;
    }
    function r(v, h) {
      for (v = /* @__PURE__ */ new Map(); h !== null; ) h.key !== null ? v.set(h.key, h) : v.set(h.index, h), h = h.sibling;
      return v;
    }
    function l(v, h) {
      return v = qn(v, h), v.index = 0, v.sibling = null, v;
    }
    function i(v, h, g) {
      return v.index = g, e ? (g = v.alternate, g !== null ? (g = g.index, g < h ? (v.flags |= 2, h) : g) : (v.flags |= 2, h)) : (v.flags |= 1048576, h);
    }
    function s(v) {
      return e && v.alternate === null && (v.flags |= 2), v;
    }
    function d(v, h, g, R) {
      return h === null || h.tag !== 6 ? (h = po(g, v.mode, R), h.return = v, h) : (h = l(h, g), h.return = v, h);
    }
    function f(v, h, g, R) {
      var Q = g.type;
      return Q === D ? _(v, h, g.props.children, R, g.key) : h !== null && (h.elementType === Q || typeof Q == "object" && Q !== null && Q.$$typeof === Re && Lu(Q) === h.type) ? (R = l(h, g.props), R.ref = ll(v, h, g), R.return = v, R) : (R = ki(g.type, g.key, g.props, null, v.mode, R), R.ref = ll(v, h, g), R.return = v, R);
    }
    function w(v, h, g, R) {
      return h === null || h.tag !== 4 || h.stateNode.containerInfo !== g.containerInfo || h.stateNode.implementation !== g.implementation ? (h = ho(g, v.mode, R), h.return = v, h) : (h = l(h, g.children || []), h.return = v, h);
    }
    function _(v, h, g, R, Q) {
      return h === null || h.tag !== 7 ? (h = nr(g, v.mode, R, Q), h.return = v, h) : (h = l(h, g), h.return = v, h);
    }
    function z(v, h, g) {
      if (typeof h == "string" && h !== "" || typeof h == "number") return h = po("" + h, v.mode, g), h.return = v, h;
      if (typeof h == "object" && h !== null) {
        switch (h.$$typeof) {
          case he:
            return g = ki(h.type, h.key, h.props, null, v.mode, g), g.ref = ll(v, null, h), g.return = v, g;
          case ge:
            return h = ho(h, v.mode, g), h.return = v, h;
          case Re:
            var R = h._init;
            return z(v, R(h._payload), g);
        }
        if (xe(h) || H(h)) return h = nr(h, v.mode, g, null), h.return = v, h;
        Zl(v, h);
      }
      return null;
    }
    function N(v, h, g, R) {
      var Q = h !== null ? h.key : null;
      if (typeof g == "string" && g !== "" || typeof g == "number") return Q !== null ? null : d(v, h, "" + g, R);
      if (typeof g == "object" && g !== null) {
        switch (g.$$typeof) {
          case he:
            return g.key === Q ? f(v, h, g, R) : null;
          case ge:
            return g.key === Q ? w(v, h, g, R) : null;
          case Re:
            return Q = g._init, N(
              v,
              h,
              Q(g._payload),
              R
            );
        }
        if (xe(g) || H(g)) return Q !== null ? null : _(v, h, g, R, null);
        Zl(v, g);
      }
      return null;
    }
    function $(v, h, g, R, Q) {
      if (typeof R == "string" && R !== "" || typeof R == "number") return v = v.get(g) || null, d(h, v, "" + R, Q);
      if (typeof R == "object" && R !== null) {
        switch (R.$$typeof) {
          case he:
            return v = v.get(R.key === null ? g : R.key) || null, f(h, v, R, Q);
          case ge:
            return v = v.get(R.key === null ? g : R.key) || null, w(h, v, R, Q);
          case Re:
            var le = R._init;
            return $(v, h, g, le(R._payload), Q);
        }
        if (xe(R) || H(R)) return v = v.get(g) || null, _(h, v, R, Q, null);
        Zl(h, R);
      }
      return null;
    }
    function U(v, h, g, R) {
      for (var Q = null, le = null, ie = h, oe = h = 0, et = null; ie !== null && oe < g.length; oe++) {
        ie.index > oe ? (et = ie, ie = null) : et = ie.sibling;
        var Ne = N(v, ie, g[oe], R);
        if (Ne === null) {
          ie === null && (ie = et);
          break;
        }
        e && ie && Ne.alternate === null && t(v, ie), h = i(Ne, h, oe), le === null ? Q = Ne : le.sibling = Ne, le = Ne, ie = et;
      }
      if (oe === g.length) return n(v, ie), Ue && Gn(v, oe), Q;
      if (ie === null) {
        for (; oe < g.length; oe++) ie = z(v, g[oe], R), ie !== null && (h = i(ie, h, oe), le === null ? Q = ie : le.sibling = ie, le = ie);
        return Ue && Gn(v, oe), Q;
      }
      for (ie = r(v, ie); oe < g.length; oe++) et = $(ie, v, oe, g[oe], R), et !== null && (e && et.alternate !== null && ie.delete(et.key === null ? oe : et.key), h = i(et, h, oe), le === null ? Q = et : le.sibling = et, le = et);
      return e && ie.forEach(function(Un) {
        return t(v, Un);
      }), Ue && Gn(v, oe), Q;
    }
    function W(v, h, g, R) {
      var Q = H(g);
      if (typeof Q != "function") throw Error(a(150));
      if (g = Q.call(g), g == null) throw Error(a(151));
      for (var le = Q = null, ie = h, oe = h = 0, et = null, Ne = g.next(); ie !== null && !Ne.done; oe++, Ne = g.next()) {
        ie.index > oe ? (et = ie, ie = null) : et = ie.sibling;
        var Un = N(v, ie, Ne.value, R);
        if (Un === null) {
          ie === null && (ie = et);
          break;
        }
        e && ie && Un.alternate === null && t(v, ie), h = i(Un, h, oe), le === null ? Q = Un : le.sibling = Un, le = Un, ie = et;
      }
      if (Ne.done) return n(
        v,
        ie
      ), Ue && Gn(v, oe), Q;
      if (ie === null) {
        for (; !Ne.done; oe++, Ne = g.next()) Ne = z(v, Ne.value, R), Ne !== null && (h = i(Ne, h, oe), le === null ? Q = Ne : le.sibling = Ne, le = Ne);
        return Ue && Gn(v, oe), Q;
      }
      for (ie = r(v, ie); !Ne.done; oe++, Ne = g.next()) Ne = $(ie, v, oe, Ne.value, R), Ne !== null && (e && Ne.alternate !== null && ie.delete(Ne.key === null ? oe : Ne.key), h = i(Ne, h, oe), le === null ? Q = Ne : le.sibling = Ne, le = Ne);
      return e && ie.forEach(function(yf) {
        return t(v, yf);
      }), Ue && Gn(v, oe), Q;
    }
    function Qe(v, h, g, R) {
      if (typeof g == "object" && g !== null && g.type === D && g.key === null && (g = g.props.children), typeof g == "object" && g !== null) {
        switch (g.$$typeof) {
          case he:
            e: {
              for (var Q = g.key, le = h; le !== null; ) {
                if (le.key === Q) {
                  if (Q = g.type, Q === D) {
                    if (le.tag === 7) {
                      n(v, le.sibling), h = l(le, g.props.children), h.return = v, v = h;
                      break e;
                    }
                  } else if (le.elementType === Q || typeof Q == "object" && Q !== null && Q.$$typeof === Re && Lu(Q) === le.type) {
                    n(v, le.sibling), h = l(le, g.props), h.ref = ll(v, le, g), h.return = v, v = h;
                    break e;
                  }
                  n(v, le);
                  break;
                } else t(v, le);
                le = le.sibling;
              }
              g.type === D ? (h = nr(g.props.children, v.mode, R, g.key), h.return = v, v = h) : (R = ki(g.type, g.key, g.props, null, v.mode, R), R.ref = ll(v, h, g), R.return = v, v = R);
            }
            return s(v);
          case ge:
            e: {
              for (le = g.key; h !== null; ) {
                if (h.key === le) if (h.tag === 4 && h.stateNode.containerInfo === g.containerInfo && h.stateNode.implementation === g.implementation) {
                  n(v, h.sibling), h = l(h, g.children || []), h.return = v, v = h;
                  break e;
                } else {
                  n(v, h);
                  break;
                }
                else t(v, h);
                h = h.sibling;
              }
              h = ho(g, v.mode, R), h.return = v, v = h;
            }
            return s(v);
          case Re:
            return le = g._init, Qe(v, h, le(g._payload), R);
        }
        if (xe(g)) return U(v, h, g, R);
        if (H(g)) return W(v, h, g, R);
        Zl(v, g);
      }
      return typeof g == "string" && g !== "" || typeof g == "number" ? (g = "" + g, h !== null && h.tag === 6 ? (n(v, h.sibling), h = l(h, g), h.return = v, v = h) : (n(v, h), h = po(g, v.mode, R), h.return = v, v = h), s(v)) : n(v, h);
    }
    return Qe;
  }
  var kr = Pu(!0), Tu = Pu(!1), Jl = Ln(null), bl = null, Sr = null, Ss = null;
  function js() {
    Ss = Sr = bl = null;
  }
  function Es(e) {
    var t = Jl.current;
    $e(Jl), e._currentValue = t;
  }
  function Ns(e, t, n) {
    for (; e !== null; ) {
      var r = e.alternate;
      if ((e.childLanes & t) !== t ? (e.childLanes |= t, r !== null && (r.childLanes |= t)) : r !== null && (r.childLanes & t) !== t && (r.childLanes |= t), e === n) break;
      e = e.return;
    }
  }
  function jr(e, t) {
    bl = e, Ss = Sr = null, e = e.dependencies, e !== null && e.firstContext !== null && ((e.lanes & t) !== 0 && (xt = !0), e.firstContext = null);
  }
  function Tt(e) {
    var t = e._currentValue;
    if (Ss !== e) if (e = { context: e, memoizedValue: t, next: null }, Sr === null) {
      if (bl === null) throw Error(a(308));
      Sr = e, bl.dependencies = { lanes: 0, firstContext: e };
    } else Sr = Sr.next = e;
    return t;
  }
  var Yn = null;
  function _s(e) {
    Yn === null ? Yn = [e] : Yn.push(e);
  }
  function Mu(e, t, n, r) {
    var l = t.interleaved;
    return l === null ? (n.next = n, _s(t)) : (n.next = l.next, l.next = n), t.interleaved = n, vn(e, r);
  }
  function vn(e, t) {
    e.lanes |= t;
    var n = e.alternate;
    for (n !== null && (n.lanes |= t), n = e, e = e.return; e !== null; ) e.childLanes |= t, n = e.alternate, n !== null && (n.childLanes |= t), n = e, e = e.return;
    return n.tag === 3 ? n.stateNode : null;
  }
  var Mn = !1;
  function Cs(e) {
    e.updateQueue = { baseState: e.memoizedState, firstBaseUpdate: null, lastBaseUpdate: null, shared: { pending: null, interleaved: null, lanes: 0 }, effects: null };
  }
  function Au(e, t) {
    e = e.updateQueue, t.updateQueue === e && (t.updateQueue = { baseState: e.baseState, firstBaseUpdate: e.firstBaseUpdate, lastBaseUpdate: e.lastBaseUpdate, shared: e.shared, effects: e.effects });
  }
  function yn(e, t) {
    return { eventTime: e, lane: t, tag: 0, payload: null, callback: null, next: null };
  }
  function An(e, t, n) {
    var r = e.updateQueue;
    if (r === null) return null;
    if (r = r.shared, (je & 2) !== 0) {
      var l = r.pending;
      return l === null ? t.next = t : (t.next = l.next, l.next = t), r.pending = t, vn(e, n);
    }
    return l = r.interleaved, l === null ? (t.next = t, _s(r)) : (t.next = l.next, l.next = t), r.interleaved = t, vn(e, n);
  }
  function ei(e, t, n) {
    if (t = t.updateQueue, t !== null && (t = t.shared, (n & 4194240) !== 0)) {
      var r = t.lanes;
      r &= e.pendingLanes, n |= r, t.lanes = n, Ui(e, n);
    }
  }
  function Ou(e, t) {
    var n = e.updateQueue, r = e.alternate;
    if (r !== null && (r = r.updateQueue, n === r)) {
      var l = null, i = null;
      if (n = n.firstBaseUpdate, n !== null) {
        do {
          var s = { eventTime: n.eventTime, lane: n.lane, tag: n.tag, payload: n.payload, callback: n.callback, next: null };
          i === null ? l = i = s : i = i.next = s, n = n.next;
        } while (n !== null);
        i === null ? l = i = t : i = i.next = t;
      } else l = i = t;
      n = { baseState: r.baseState, firstBaseUpdate: l, lastBaseUpdate: i, shared: r.shared, effects: r.effects }, e.updateQueue = n;
      return;
    }
    e = n.lastBaseUpdate, e === null ? n.firstBaseUpdate = t : e.next = t, n.lastBaseUpdate = t;
  }
  function ti(e, t, n, r) {
    var l = e.updateQueue;
    Mn = !1;
    var i = l.firstBaseUpdate, s = l.lastBaseUpdate, d = l.shared.pending;
    if (d !== null) {
      l.shared.pending = null;
      var f = d, w = f.next;
      f.next = null, s === null ? i = w : s.next = w, s = f;
      var _ = e.alternate;
      _ !== null && (_ = _.updateQueue, d = _.lastBaseUpdate, d !== s && (d === null ? _.firstBaseUpdate = w : d.next = w, _.lastBaseUpdate = f));
    }
    if (i !== null) {
      var z = l.baseState;
      s = 0, _ = w = f = null, d = i;
      do {
        var N = d.lane, $ = d.eventTime;
        if ((r & N) === N) {
          _ !== null && (_ = _.next = {
            eventTime: $,
            lane: 0,
            tag: d.tag,
            payload: d.payload,
            callback: d.callback,
            next: null
          });
          e: {
            var U = e, W = d;
            switch (N = t, $ = n, W.tag) {
              case 1:
                if (U = W.payload, typeof U == "function") {
                  z = U.call($, z, N);
                  break e;
                }
                z = U;
                break e;
              case 3:
                U.flags = U.flags & -65537 | 128;
              case 0:
                if (U = W.payload, N = typeof U == "function" ? U.call($, z, N) : U, N == null) break e;
                z = M({}, z, N);
                break e;
              case 2:
                Mn = !0;
            }
          }
          d.callback !== null && d.lane !== 0 && (e.flags |= 64, N = l.effects, N === null ? l.effects = [d] : N.push(d));
        } else $ = { eventTime: $, lane: N, tag: d.tag, payload: d.payload, callback: d.callback, next: null }, _ === null ? (w = _ = $, f = z) : _ = _.next = $, s |= N;
        if (d = d.next, d === null) {
          if (d = l.shared.pending, d === null) break;
          N = d, d = N.next, N.next = null, l.lastBaseUpdate = N, l.shared.pending = null;
        }
      } while (!0);
      if (_ === null && (f = z), l.baseState = f, l.firstBaseUpdate = w, l.lastBaseUpdate = _, t = l.shared.interleaved, t !== null) {
        l = t;
        do
          s |= l.lane, l = l.next;
        while (l !== t);
      } else i === null && (l.shared.lanes = 0);
      Jn |= s, e.lanes = s, e.memoizedState = z;
    }
  }
  function Fu(e, t, n) {
    if (e = t.effects, t.effects = null, e !== null) for (t = 0; t < e.length; t++) {
      var r = e[t], l = r.callback;
      if (l !== null) {
        if (r.callback = null, r = n, typeof l != "function") throw Error(a(191, l));
        l.call(r);
      }
    }
  }
  var il = {}, en = Ln(il), sl = Ln(il), ol = Ln(il);
  function Xn(e) {
    if (e === il) throw Error(a(174));
    return e;
  }
  function zs(e, t) {
    switch (Ie(ol, t), Ie(sl, e), Ie(en, il), e = t.nodeType, e) {
      case 9:
      case 11:
        t = (t = t.documentElement) ? t.namespaceURI : on(null, "");
        break;
      default:
        e = e === 8 ? t.parentNode : t, t = e.namespaceURI || null, e = e.tagName, t = on(t, e);
    }
    $e(en), Ie(en, t);
  }
  function Er() {
    $e(en), $e(sl), $e(ol);
  }
  function Iu(e) {
    Xn(ol.current);
    var t = Xn(en.current), n = on(t, e.type);
    t !== n && (Ie(sl, e), Ie(en, n));
  }
  function Rs(e) {
    sl.current === e && ($e(en), $e(sl));
  }
  var Be = Ln(0);
  function ni(e) {
    for (var t = e; t !== null; ) {
      if (t.tag === 13) {
        var n = t.memoizedState;
        if (n !== null && (n = n.dehydrated, n === null || n.data === "$?" || n.data === "$!")) return t;
      } else if (t.tag === 19 && t.memoizedProps.revealOrder !== void 0) {
        if ((t.flags & 128) !== 0) return t;
      } else if (t.child !== null) {
        t.child.return = t, t = t.child;
        continue;
      }
      if (t === e) break;
      for (; t.sibling === null; ) {
        if (t.return === null || t.return === e) return null;
        t = t.return;
      }
      t.sibling.return = t.return, t = t.sibling;
    }
    return null;
  }
  var Ls = [];
  function Ps() {
    for (var e = 0; e < Ls.length; e++) Ls[e]._workInProgressVersionPrimary = null;
    Ls.length = 0;
  }
  var ri = ee.ReactCurrentDispatcher, Ts = ee.ReactCurrentBatchConfig, Zn = 0, We = null, Ye = null, Je = null, li = !1, ul = !1, al = 0, Dd = 0;
  function ot() {
    throw Error(a(321));
  }
  function Ms(e, t) {
    if (t === null) return !1;
    for (var n = 0; n < t.length && n < e.length; n++) if (!Bt(e[n], t[n])) return !1;
    return !0;
  }
  function As(e, t, n, r, l, i) {
    if (Zn = i, We = t, t.memoizedState = null, t.updateQueue = null, t.lanes = 0, ri.current = e === null || e.memoizedState === null ? Bd : Wd, e = n(r, l), ul) {
      i = 0;
      do {
        if (ul = !1, al = 0, 25 <= i) throw Error(a(301));
        i += 1, Je = Ye = null, t.updateQueue = null, ri.current = Hd, e = n(r, l);
      } while (ul);
    }
    if (ri.current = oi, t = Ye !== null && Ye.next !== null, Zn = 0, Je = Ye = We = null, li = !1, t) throw Error(a(300));
    return e;
  }
  function Os() {
    var e = al !== 0;
    return al = 0, e;
  }
  function tn() {
    var e = { memoizedState: null, baseState: null, baseQueue: null, queue: null, next: null };
    return Je === null ? We.memoizedState = Je = e : Je = Je.next = e, Je;
  }
  function Mt() {
    if (Ye === null) {
      var e = We.alternate;
      e = e !== null ? e.memoizedState : null;
    } else e = Ye.next;
    var t = Je === null ? We.memoizedState : Je.next;
    if (t !== null) Je = t, Ye = e;
    else {
      if (e === null) throw Error(a(310));
      Ye = e, e = { memoizedState: Ye.memoizedState, baseState: Ye.baseState, baseQueue: Ye.baseQueue, queue: Ye.queue, next: null }, Je === null ? We.memoizedState = Je = e : Je = Je.next = e;
    }
    return Je;
  }
  function cl(e, t) {
    return typeof t == "function" ? t(e) : t;
  }
  function Fs(e) {
    var t = Mt(), n = t.queue;
    if (n === null) throw Error(a(311));
    n.lastRenderedReducer = e;
    var r = Ye, l = r.baseQueue, i = n.pending;
    if (i !== null) {
      if (l !== null) {
        var s = l.next;
        l.next = i.next, i.next = s;
      }
      r.baseQueue = l = i, n.pending = null;
    }
    if (l !== null) {
      i = l.next, r = r.baseState;
      var d = s = null, f = null, w = i;
      do {
        var _ = w.lane;
        if ((Zn & _) === _) f !== null && (f = f.next = { lane: 0, action: w.action, hasEagerState: w.hasEagerState, eagerState: w.eagerState, next: null }), r = w.hasEagerState ? w.eagerState : e(r, w.action);
        else {
          var z = {
            lane: _,
            action: w.action,
            hasEagerState: w.hasEagerState,
            eagerState: w.eagerState,
            next: null
          };
          f === null ? (d = f = z, s = r) : f = f.next = z, We.lanes |= _, Jn |= _;
        }
        w = w.next;
      } while (w !== null && w !== i);
      f === null ? s = r : f.next = d, Bt(r, t.memoizedState) || (xt = !0), t.memoizedState = r, t.baseState = s, t.baseQueue = f, n.lastRenderedState = r;
    }
    if (e = n.interleaved, e !== null) {
      l = e;
      do
        i = l.lane, We.lanes |= i, Jn |= i, l = l.next;
      while (l !== e);
    } else l === null && (n.lanes = 0);
    return [t.memoizedState, n.dispatch];
  }
  function Is(e) {
    var t = Mt(), n = t.queue;
    if (n === null) throw Error(a(311));
    n.lastRenderedReducer = e;
    var r = n.dispatch, l = n.pending, i = t.memoizedState;
    if (l !== null) {
      n.pending = null;
      var s = l = l.next;
      do
        i = e(i, s.action), s = s.next;
      while (s !== l);
      Bt(i, t.memoizedState) || (xt = !0), t.memoizedState = i, t.baseQueue === null && (t.baseState = i), n.lastRenderedState = i;
    }
    return [i, r];
  }
  function Du() {
  }
  function $u(e, t) {
    var n = We, r = Mt(), l = t(), i = !Bt(r.memoizedState, l);
    if (i && (r.memoizedState = l, xt = !0), r = r.queue, Ds(Bu.bind(null, n, r, e), [e]), r.getSnapshot !== t || i || Je !== null && Je.memoizedState.tag & 1) {
      if (n.flags |= 2048, dl(9, Uu.bind(null, n, r, l, t), void 0, null), be === null) throw Error(a(349));
      (Zn & 30) !== 0 || qu(n, t, l);
    }
    return l;
  }
  function qu(e, t, n) {
    e.flags |= 16384, e = { getSnapshot: t, value: n }, t = We.updateQueue, t === null ? (t = { lastEffect: null, stores: null }, We.updateQueue = t, t.stores = [e]) : (n = t.stores, n === null ? t.stores = [e] : n.push(e));
  }
  function Uu(e, t, n, r) {
    t.value = n, t.getSnapshot = r, Wu(t) && Hu(e);
  }
  function Bu(e, t, n) {
    return n(function() {
      Wu(t) && Hu(e);
    });
  }
  function Wu(e) {
    var t = e.getSnapshot;
    e = e.value;
    try {
      var n = t();
      return !Bt(e, n);
    } catch {
      return !0;
    }
  }
  function Hu(e) {
    var t = vn(e, 1);
    t !== null && Kt(t, e, 1, -1);
  }
  function Vu(e) {
    var t = tn();
    return typeof e == "function" && (e = e()), t.memoizedState = t.baseState = e, e = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: cl, lastRenderedState: e }, t.queue = e, e = e.dispatch = Ud.bind(null, We, e), [t.memoizedState, e];
  }
  function dl(e, t, n, r) {
    return e = { tag: e, create: t, destroy: n, deps: r, next: null }, t = We.updateQueue, t === null ? (t = { lastEffect: null, stores: null }, We.updateQueue = t, t.lastEffect = e.next = e) : (n = t.lastEffect, n === null ? t.lastEffect = e.next = e : (r = n.next, n.next = e, e.next = r, t.lastEffect = e)), e;
  }
  function Qu() {
    return Mt().memoizedState;
  }
  function ii(e, t, n, r) {
    var l = tn();
    We.flags |= e, l.memoizedState = dl(1 | t, n, void 0, r === void 0 ? null : r);
  }
  function si(e, t, n, r) {
    var l = Mt();
    r = r === void 0 ? null : r;
    var i = void 0;
    if (Ye !== null) {
      var s = Ye.memoizedState;
      if (i = s.destroy, r !== null && Ms(r, s.deps)) {
        l.memoizedState = dl(t, n, i, r);
        return;
      }
    }
    We.flags |= e, l.memoizedState = dl(1 | t, n, i, r);
  }
  function Ku(e, t) {
    return ii(8390656, 8, e, t);
  }
  function Ds(e, t) {
    return si(2048, 8, e, t);
  }
  function Gu(e, t) {
    return si(4, 2, e, t);
  }
  function Yu(e, t) {
    return si(4, 4, e, t);
  }
  function Xu(e, t) {
    if (typeof t == "function") return e = e(), t(e), function() {
      t(null);
    };
    if (t != null) return e = e(), t.current = e, function() {
      t.current = null;
    };
  }
  function Zu(e, t, n) {
    return n = n != null ? n.concat([e]) : null, si(4, 4, Xu.bind(null, t, e), n);
  }
  function $s() {
  }
  function Ju(e, t) {
    var n = Mt();
    t = t === void 0 ? null : t;
    var r = n.memoizedState;
    return r !== null && t !== null && Ms(t, r[1]) ? r[0] : (n.memoizedState = [e, t], e);
  }
  function bu(e, t) {
    var n = Mt();
    t = t === void 0 ? null : t;
    var r = n.memoizedState;
    return r !== null && t !== null && Ms(t, r[1]) ? r[0] : (e = e(), n.memoizedState = [e, t], e);
  }
  function ea(e, t, n) {
    return (Zn & 21) === 0 ? (e.baseState && (e.baseState = !1, xt = !0), e.memoizedState = n) : (Bt(n, t) || (n = Lo(), We.lanes |= n, Jn |= n, e.baseState = !0), t);
  }
  function $d(e, t) {
    var n = Pe;
    Pe = n !== 0 && 4 > n ? n : 4, e(!0);
    var r = Ts.transition;
    Ts.transition = {};
    try {
      e(!1), t();
    } finally {
      Pe = n, Ts.transition = r;
    }
  }
  function ta() {
    return Mt().memoizedState;
  }
  function qd(e, t, n) {
    var r = Dn(e);
    if (n = { lane: r, action: n, hasEagerState: !1, eagerState: null, next: null }, na(e)) ra(t, n);
    else if (n = Mu(e, t, n, r), n !== null) {
      var l = ft();
      Kt(n, e, r, l), la(n, t, r);
    }
  }
  function Ud(e, t, n) {
    var r = Dn(e), l = { lane: r, action: n, hasEagerState: !1, eagerState: null, next: null };
    if (na(e)) ra(t, l);
    else {
      var i = e.alternate;
      if (e.lanes === 0 && (i === null || i.lanes === 0) && (i = t.lastRenderedReducer, i !== null)) try {
        var s = t.lastRenderedState, d = i(s, n);
        if (l.hasEagerState = !0, l.eagerState = d, Bt(d, s)) {
          var f = t.interleaved;
          f === null ? (l.next = l, _s(t)) : (l.next = f.next, f.next = l), t.interleaved = l;
          return;
        }
      } catch {
      } finally {
      }
      n = Mu(e, t, l, r), n !== null && (l = ft(), Kt(n, e, r, l), la(n, t, r));
    }
  }
  function na(e) {
    var t = e.alternate;
    return e === We || t !== null && t === We;
  }
  function ra(e, t) {
    ul = li = !0;
    var n = e.pending;
    n === null ? t.next = t : (t.next = n.next, n.next = t), e.pending = t;
  }
  function la(e, t, n) {
    if ((n & 4194240) !== 0) {
      var r = t.lanes;
      r &= e.pendingLanes, n |= r, t.lanes = n, Ui(e, n);
    }
  }
  var oi = { readContext: Tt, useCallback: ot, useContext: ot, useEffect: ot, useImperativeHandle: ot, useInsertionEffect: ot, useLayoutEffect: ot, useMemo: ot, useReducer: ot, useRef: ot, useState: ot, useDebugValue: ot, useDeferredValue: ot, useTransition: ot, useMutableSource: ot, useSyncExternalStore: ot, useId: ot, unstable_isNewReconciler: !1 }, Bd = { readContext: Tt, useCallback: function(e, t) {
    return tn().memoizedState = [e, t === void 0 ? null : t], e;
  }, useContext: Tt, useEffect: Ku, useImperativeHandle: function(e, t, n) {
    return n = n != null ? n.concat([e]) : null, ii(
      4194308,
      4,
      Xu.bind(null, t, e),
      n
    );
  }, useLayoutEffect: function(e, t) {
    return ii(4194308, 4, e, t);
  }, useInsertionEffect: function(e, t) {
    return ii(4, 2, e, t);
  }, useMemo: function(e, t) {
    var n = tn();
    return t = t === void 0 ? null : t, e = e(), n.memoizedState = [e, t], e;
  }, useReducer: function(e, t, n) {
    var r = tn();
    return t = n !== void 0 ? n(t) : t, r.memoizedState = r.baseState = t, e = { pending: null, interleaved: null, lanes: 0, dispatch: null, lastRenderedReducer: e, lastRenderedState: t }, r.queue = e, e = e.dispatch = qd.bind(null, We, e), [r.memoizedState, e];
  }, useRef: function(e) {
    var t = tn();
    return e = { current: e }, t.memoizedState = e;
  }, useState: Vu, useDebugValue: $s, useDeferredValue: function(e) {
    return tn().memoizedState = e;
  }, useTransition: function() {
    var e = Vu(!1), t = e[0];
    return e = $d.bind(null, e[1]), tn().memoizedState = e, [t, e];
  }, useMutableSource: function() {
  }, useSyncExternalStore: function(e, t, n) {
    var r = We, l = tn();
    if (Ue) {
      if (n === void 0) throw Error(a(407));
      n = n();
    } else {
      if (n = t(), be === null) throw Error(a(349));
      (Zn & 30) !== 0 || qu(r, t, n);
    }
    l.memoizedState = n;
    var i = { value: n, getSnapshot: t };
    return l.queue = i, Ku(Bu.bind(
      null,
      r,
      i,
      e
    ), [e]), r.flags |= 2048, dl(9, Uu.bind(null, r, i, n, t), void 0, null), n;
  }, useId: function() {
    var e = tn(), t = be.identifierPrefix;
    if (Ue) {
      var n = mn, r = hn;
      n = (r & ~(1 << 32 - Ut(r) - 1)).toString(32) + n, t = ":" + t + "R" + n, n = al++, 0 < n && (t += "H" + n.toString(32)), t += ":";
    } else n = Dd++, t = ":" + t + "r" + n.toString(32) + ":";
    return e.memoizedState = t;
  }, unstable_isNewReconciler: !1 }, Wd = {
    readContext: Tt,
    useCallback: Ju,
    useContext: Tt,
    useEffect: Ds,
    useImperativeHandle: Zu,
    useInsertionEffect: Gu,
    useLayoutEffect: Yu,
    useMemo: bu,
    useReducer: Fs,
    useRef: Qu,
    useState: function() {
      return Fs(cl);
    },
    useDebugValue: $s,
    useDeferredValue: function(e) {
      var t = Mt();
      return ea(t, Ye.memoizedState, e);
    },
    useTransition: function() {
      var e = Fs(cl)[0], t = Mt().memoizedState;
      return [e, t];
    },
    useMutableSource: Du,
    useSyncExternalStore: $u,
    useId: ta,
    unstable_isNewReconciler: !1
  }, Hd = { readContext: Tt, useCallback: Ju, useContext: Tt, useEffect: Ds, useImperativeHandle: Zu, useInsertionEffect: Gu, useLayoutEffect: Yu, useMemo: bu, useReducer: Is, useRef: Qu, useState: function() {
    return Is(cl);
  }, useDebugValue: $s, useDeferredValue: function(e) {
    var t = Mt();
    return Ye === null ? t.memoizedState = e : ea(t, Ye.memoizedState, e);
  }, useTransition: function() {
    var e = Is(cl)[0], t = Mt().memoizedState;
    return [e, t];
  }, useMutableSource: Du, useSyncExternalStore: $u, useId: ta, unstable_isNewReconciler: !1 };
  function Ht(e, t) {
    if (e && e.defaultProps) {
      t = M({}, t), e = e.defaultProps;
      for (var n in e) t[n] === void 0 && (t[n] = e[n]);
      return t;
    }
    return t;
  }
  function qs(e, t, n, r) {
    t = e.memoizedState, n = n(r, t), n = n == null ? t : M({}, t, n), e.memoizedState = n, e.lanes === 0 && (e.updateQueue.baseState = n);
  }
  var ui = { isMounted: function(e) {
    return (e = e._reactInternals) ? vt(e) === e : !1;
  }, enqueueSetState: function(e, t, n) {
    e = e._reactInternals;
    var r = ft(), l = Dn(e), i = yn(r, l);
    i.payload = t, n != null && (i.callback = n), t = An(e, i, l), t !== null && (Kt(t, e, l, r), ei(t, e, l));
  }, enqueueReplaceState: function(e, t, n) {
    e = e._reactInternals;
    var r = ft(), l = Dn(e), i = yn(r, l);
    i.tag = 1, i.payload = t, n != null && (i.callback = n), t = An(e, i, l), t !== null && (Kt(t, e, l, r), ei(t, e, l));
  }, enqueueForceUpdate: function(e, t) {
    e = e._reactInternals;
    var n = ft(), r = Dn(e), l = yn(n, r);
    l.tag = 2, t != null && (l.callback = t), t = An(e, l, r), t !== null && (Kt(t, e, r, n), ei(t, e, r));
  } };
  function ia(e, t, n, r, l, i, s) {
    return e = e.stateNode, typeof e.shouldComponentUpdate == "function" ? e.shouldComponentUpdate(r, i, s) : t.prototype && t.prototype.isPureReactComponent ? !Zr(n, r) || !Zr(l, i) : !0;
  }
  function sa(e, t, n) {
    var r = !1, l = Pn, i = t.contextType;
    return typeof i == "object" && i !== null ? i = Tt(i) : (l = wt(t) ? Qn : st.current, r = t.contextTypes, i = (r = r != null) ? yr(e, l) : Pn), t = new t(n, i), e.memoizedState = t.state !== null && t.state !== void 0 ? t.state : null, t.updater = ui, e.stateNode = t, t._reactInternals = e, r && (e = e.stateNode, e.__reactInternalMemoizedUnmaskedChildContext = l, e.__reactInternalMemoizedMaskedChildContext = i), t;
  }
  function oa(e, t, n, r) {
    e = t.state, typeof t.componentWillReceiveProps == "function" && t.componentWillReceiveProps(n, r), typeof t.UNSAFE_componentWillReceiveProps == "function" && t.UNSAFE_componentWillReceiveProps(n, r), t.state !== e && ui.enqueueReplaceState(t, t.state, null);
  }
  function Us(e, t, n, r) {
    var l = e.stateNode;
    l.props = n, l.state = e.memoizedState, l.refs = {}, Cs(e);
    var i = t.contextType;
    typeof i == "object" && i !== null ? l.context = Tt(i) : (i = wt(t) ? Qn : st.current, l.context = yr(e, i)), l.state = e.memoizedState, i = t.getDerivedStateFromProps, typeof i == "function" && (qs(e, t, i, n), l.state = e.memoizedState), typeof t.getDerivedStateFromProps == "function" || typeof l.getSnapshotBeforeUpdate == "function" || typeof l.UNSAFE_componentWillMount != "function" && typeof l.componentWillMount != "function" || (t = l.state, typeof l.componentWillMount == "function" && l.componentWillMount(), typeof l.UNSAFE_componentWillMount == "function" && l.UNSAFE_componentWillMount(), t !== l.state && ui.enqueueReplaceState(l, l.state, null), ti(e, n, l, r), l.state = e.memoizedState), typeof l.componentDidMount == "function" && (e.flags |= 4194308);
  }
  function Nr(e, t) {
    try {
      var n = "", r = t;
      do
        n += E(r), r = r.return;
      while (r);
      var l = n;
    } catch (i) {
      l = `
Error generating stack: ` + i.message + `
` + i.stack;
    }
    return { value: e, source: t, stack: l, digest: null };
  }
  function Bs(e, t, n) {
    return { value: e, source: null, stack: n ?? null, digest: t ?? null };
  }
  function Ws(e, t) {
    try {
      console.error(t.value);
    } catch (n) {
      setTimeout(function() {
        throw n;
      });
    }
  }
  var Vd = typeof WeakMap == "function" ? WeakMap : Map;
  function ua(e, t, n) {
    n = yn(-1, n), n.tag = 3, n.payload = { element: null };
    var r = t.value;
    return n.callback = function() {
      mi || (mi = !0, lo = r), Ws(e, t);
    }, n;
  }
  function aa(e, t, n) {
    n = yn(-1, n), n.tag = 3;
    var r = e.type.getDerivedStateFromError;
    if (typeof r == "function") {
      var l = t.value;
      n.payload = function() {
        return r(l);
      }, n.callback = function() {
        Ws(e, t);
      };
    }
    var i = e.stateNode;
    return i !== null && typeof i.componentDidCatch == "function" && (n.callback = function() {
      Ws(e, t), typeof r != "function" && (Fn === null ? Fn = /* @__PURE__ */ new Set([this]) : Fn.add(this));
      var s = t.stack;
      this.componentDidCatch(t.value, { componentStack: s !== null ? s : "" });
    }), n;
  }
  function ca(e, t, n) {
    var r = e.pingCache;
    if (r === null) {
      r = e.pingCache = new Vd();
      var l = /* @__PURE__ */ new Set();
      r.set(t, l);
    } else l = r.get(t), l === void 0 && (l = /* @__PURE__ */ new Set(), r.set(t, l));
    l.has(n) || (l.add(n), e = sf.bind(null, e, t, n), t.then(e, e));
  }
  function da(e) {
    do {
      var t;
      if ((t = e.tag === 13) && (t = e.memoizedState, t = t !== null ? t.dehydrated !== null : !0), t) return e;
      e = e.return;
    } while (e !== null);
    return null;
  }
  function fa(e, t, n, r, l) {
    return (e.mode & 1) === 0 ? (e === t ? e.flags |= 65536 : (e.flags |= 128, n.flags |= 131072, n.flags &= -52805, n.tag === 1 && (n.alternate === null ? n.tag = 17 : (t = yn(-1, 1), t.tag = 2, An(n, t, 1))), n.lanes |= 1), e) : (e.flags |= 65536, e.lanes = l, e);
  }
  var Qd = ee.ReactCurrentOwner, xt = !1;
  function dt(e, t, n, r) {
    t.child = e === null ? Tu(t, null, n, r) : kr(t, e.child, n, r);
  }
  function pa(e, t, n, r, l) {
    n = n.render;
    var i = t.ref;
    return jr(t, l), r = As(e, t, n, r, i, l), n = Os(), e !== null && !xt ? (t.updateQueue = e.updateQueue, t.flags &= -2053, e.lanes &= ~l, gn(e, t, l)) : (Ue && n && ys(t), t.flags |= 1, dt(e, t, r, l), t.child);
  }
  function ha(e, t, n, r, l) {
    if (e === null) {
      var i = n.type;
      return typeof i == "function" && !fo(i) && i.defaultProps === void 0 && n.compare === null && n.defaultProps === void 0 ? (t.tag = 15, t.type = i, ma(e, t, i, r, l)) : (e = ki(n.type, null, r, t, t.mode, l), e.ref = t.ref, e.return = t, t.child = e);
    }
    if (i = e.child, (e.lanes & l) === 0) {
      var s = i.memoizedProps;
      if (n = n.compare, n = n !== null ? n : Zr, n(s, r) && e.ref === t.ref) return gn(e, t, l);
    }
    return t.flags |= 1, e = qn(i, r), e.ref = t.ref, e.return = t, t.child = e;
  }
  function ma(e, t, n, r, l) {
    if (e !== null) {
      var i = e.memoizedProps;
      if (Zr(i, r) && e.ref === t.ref) if (xt = !1, t.pendingProps = r = i, (e.lanes & l) !== 0) (e.flags & 131072) !== 0 && (xt = !0);
      else return t.lanes = e.lanes, gn(e, t, l);
    }
    return Hs(e, t, n, r, l);
  }
  function va(e, t, n) {
    var r = t.pendingProps, l = r.children, i = e !== null ? e.memoizedState : null;
    if (r.mode === "hidden") if ((t.mode & 1) === 0) t.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, Ie(Cr, Rt), Rt |= n;
    else {
      if ((n & 1073741824) === 0) return e = i !== null ? i.baseLanes | n : n, t.lanes = t.childLanes = 1073741824, t.memoizedState = { baseLanes: e, cachePool: null, transitions: null }, t.updateQueue = null, Ie(Cr, Rt), Rt |= e, null;
      t.memoizedState = { baseLanes: 0, cachePool: null, transitions: null }, r = i !== null ? i.baseLanes : n, Ie(Cr, Rt), Rt |= r;
    }
    else i !== null ? (r = i.baseLanes | n, t.memoizedState = null) : r = n, Ie(Cr, Rt), Rt |= r;
    return dt(e, t, l, n), t.child;
  }
  function ya(e, t) {
    var n = t.ref;
    (e === null && n !== null || e !== null && e.ref !== n) && (t.flags |= 512, t.flags |= 2097152);
  }
  function Hs(e, t, n, r, l) {
    var i = wt(n) ? Qn : st.current;
    return i = yr(t, i), jr(t, l), n = As(e, t, n, r, i, l), r = Os(), e !== null && !xt ? (t.updateQueue = e.updateQueue, t.flags &= -2053, e.lanes &= ~l, gn(e, t, l)) : (Ue && r && ys(t), t.flags |= 1, dt(e, t, n, l), t.child);
  }
  function ga(e, t, n, r, l) {
    if (wt(n)) {
      var i = !0;
      Ql(t);
    } else i = !1;
    if (jr(t, l), t.stateNode === null) ci(e, t), sa(t, n, r), Us(t, n, r, l), r = !0;
    else if (e === null) {
      var s = t.stateNode, d = t.memoizedProps;
      s.props = d;
      var f = s.context, w = n.contextType;
      typeof w == "object" && w !== null ? w = Tt(w) : (w = wt(n) ? Qn : st.current, w = yr(t, w));
      var _ = n.getDerivedStateFromProps, z = typeof _ == "function" || typeof s.getSnapshotBeforeUpdate == "function";
      z || typeof s.UNSAFE_componentWillReceiveProps != "function" && typeof s.componentWillReceiveProps != "function" || (d !== r || f !== w) && oa(t, s, r, w), Mn = !1;
      var N = t.memoizedState;
      s.state = N, ti(t, r, s, l), f = t.memoizedState, d !== r || N !== f || gt.current || Mn ? (typeof _ == "function" && (qs(t, n, _, r), f = t.memoizedState), (d = Mn || ia(t, n, d, r, N, f, w)) ? (z || typeof s.UNSAFE_componentWillMount != "function" && typeof s.componentWillMount != "function" || (typeof s.componentWillMount == "function" && s.componentWillMount(), typeof s.UNSAFE_componentWillMount == "function" && s.UNSAFE_componentWillMount()), typeof s.componentDidMount == "function" && (t.flags |= 4194308)) : (typeof s.componentDidMount == "function" && (t.flags |= 4194308), t.memoizedProps = r, t.memoizedState = f), s.props = r, s.state = f, s.context = w, r = d) : (typeof s.componentDidMount == "function" && (t.flags |= 4194308), r = !1);
    } else {
      s = t.stateNode, Au(e, t), d = t.memoizedProps, w = t.type === t.elementType ? d : Ht(t.type, d), s.props = w, z = t.pendingProps, N = s.context, f = n.contextType, typeof f == "object" && f !== null ? f = Tt(f) : (f = wt(n) ? Qn : st.current, f = yr(t, f));
      var $ = n.getDerivedStateFromProps;
      (_ = typeof $ == "function" || typeof s.getSnapshotBeforeUpdate == "function") || typeof s.UNSAFE_componentWillReceiveProps != "function" && typeof s.componentWillReceiveProps != "function" || (d !== z || N !== f) && oa(t, s, r, f), Mn = !1, N = t.memoizedState, s.state = N, ti(t, r, s, l);
      var U = t.memoizedState;
      d !== z || N !== U || gt.current || Mn ? (typeof $ == "function" && (qs(t, n, $, r), U = t.memoizedState), (w = Mn || ia(t, n, w, r, N, U, f) || !1) ? (_ || typeof s.UNSAFE_componentWillUpdate != "function" && typeof s.componentWillUpdate != "function" || (typeof s.componentWillUpdate == "function" && s.componentWillUpdate(r, U, f), typeof s.UNSAFE_componentWillUpdate == "function" && s.UNSAFE_componentWillUpdate(r, U, f)), typeof s.componentDidUpdate == "function" && (t.flags |= 4), typeof s.getSnapshotBeforeUpdate == "function" && (t.flags |= 1024)) : (typeof s.componentDidUpdate != "function" || d === e.memoizedProps && N === e.memoizedState || (t.flags |= 4), typeof s.getSnapshotBeforeUpdate != "function" || d === e.memoizedProps && N === e.memoizedState || (t.flags |= 1024), t.memoizedProps = r, t.memoizedState = U), s.props = r, s.state = U, s.context = f, r = w) : (typeof s.componentDidUpdate != "function" || d === e.memoizedProps && N === e.memoizedState || (t.flags |= 4), typeof s.getSnapshotBeforeUpdate != "function" || d === e.memoizedProps && N === e.memoizedState || (t.flags |= 1024), r = !1);
    }
    return Vs(e, t, n, r, i, l);
  }
  function Vs(e, t, n, r, l, i) {
    ya(e, t);
    var s = (t.flags & 128) !== 0;
    if (!r && !s) return l && ju(t, n, !1), gn(e, t, i);
    r = t.stateNode, Qd.current = t;
    var d = s && typeof n.getDerivedStateFromError != "function" ? null : r.render();
    return t.flags |= 1, e !== null && s ? (t.child = kr(t, e.child, null, i), t.child = kr(t, null, d, i)) : dt(e, t, d, i), t.memoizedState = r.state, l && ju(t, n, !0), t.child;
  }
  function wa(e) {
    var t = e.stateNode;
    t.pendingContext ? ku(e, t.pendingContext, t.pendingContext !== t.context) : t.context && ku(e, t.context, !1), zs(e, t.containerInfo);
  }
  function xa(e, t, n, r, l) {
    return xr(), ks(l), t.flags |= 256, dt(e, t, n, r), t.child;
  }
  var Qs = { dehydrated: null, treeContext: null, retryLane: 0 };
  function Ks(e) {
    return { baseLanes: e, cachePool: null, transitions: null };
  }
  function ka(e, t, n) {
    var r = t.pendingProps, l = Be.current, i = !1, s = (t.flags & 128) !== 0, d;
    if ((d = s) || (d = e !== null && e.memoizedState === null ? !1 : (l & 2) !== 0), d ? (i = !0, t.flags &= -129) : (e === null || e.memoizedState !== null) && (l |= 1), Ie(Be, l & 1), e === null)
      return xs(t), e = t.memoizedState, e !== null && (e = e.dehydrated, e !== null) ? ((t.mode & 1) === 0 ? t.lanes = 1 : e.data === "$!" ? t.lanes = 8 : t.lanes = 1073741824, null) : (s = r.children, e = r.fallback, i ? (r = t.mode, i = t.child, s = { mode: "hidden", children: s }, (r & 1) === 0 && i !== null ? (i.childLanes = 0, i.pendingProps = s) : i = Si(s, r, 0, null), e = nr(e, r, n, null), i.return = t, e.return = t, i.sibling = e, t.child = i, t.child.memoizedState = Ks(n), t.memoizedState = Qs, e) : Gs(t, s));
    if (l = e.memoizedState, l !== null && (d = l.dehydrated, d !== null)) return Kd(e, t, s, r, d, l, n);
    if (i) {
      i = r.fallback, s = t.mode, l = e.child, d = l.sibling;
      var f = { mode: "hidden", children: r.children };
      return (s & 1) === 0 && t.child !== l ? (r = t.child, r.childLanes = 0, r.pendingProps = f, t.deletions = null) : (r = qn(l, f), r.subtreeFlags = l.subtreeFlags & 14680064), d !== null ? i = qn(d, i) : (i = nr(i, s, n, null), i.flags |= 2), i.return = t, r.return = t, r.sibling = i, t.child = r, r = i, i = t.child, s = e.child.memoizedState, s = s === null ? Ks(n) : { baseLanes: s.baseLanes | n, cachePool: null, transitions: s.transitions }, i.memoizedState = s, i.childLanes = e.childLanes & ~n, t.memoizedState = Qs, r;
    }
    return i = e.child, e = i.sibling, r = qn(i, { mode: "visible", children: r.children }), (t.mode & 1) === 0 && (r.lanes = n), r.return = t, r.sibling = null, e !== null && (n = t.deletions, n === null ? (t.deletions = [e], t.flags |= 16) : n.push(e)), t.child = r, t.memoizedState = null, r;
  }
  function Gs(e, t) {
    return t = Si({ mode: "visible", children: t }, e.mode, 0, null), t.return = e, e.child = t;
  }
  function ai(e, t, n, r) {
    return r !== null && ks(r), kr(t, e.child, null, n), e = Gs(t, t.pendingProps.children), e.flags |= 2, t.memoizedState = null, e;
  }
  function Kd(e, t, n, r, l, i, s) {
    if (n)
      return t.flags & 256 ? (t.flags &= -257, r = Bs(Error(a(422))), ai(e, t, s, r)) : t.memoizedState !== null ? (t.child = e.child, t.flags |= 128, null) : (i = r.fallback, l = t.mode, r = Si({ mode: "visible", children: r.children }, l, 0, null), i = nr(i, l, s, null), i.flags |= 2, r.return = t, i.return = t, r.sibling = i, t.child = r, (t.mode & 1) !== 0 && kr(t, e.child, null, s), t.child.memoizedState = Ks(s), t.memoizedState = Qs, i);
    if ((t.mode & 1) === 0) return ai(e, t, s, null);
    if (l.data === "$!") {
      if (r = l.nextSibling && l.nextSibling.dataset, r) var d = r.dgst;
      return r = d, i = Error(a(419)), r = Bs(i, r, void 0), ai(e, t, s, r);
    }
    if (d = (s & e.childLanes) !== 0, xt || d) {
      if (r = be, r !== null) {
        switch (s & -s) {
          case 4:
            l = 2;
            break;
          case 16:
            l = 8;
            break;
          case 64:
          case 128:
          case 256:
          case 512:
          case 1024:
          case 2048:
          case 4096:
          case 8192:
          case 16384:
          case 32768:
          case 65536:
          case 131072:
          case 262144:
          case 524288:
          case 1048576:
          case 2097152:
          case 4194304:
          case 8388608:
          case 16777216:
          case 33554432:
          case 67108864:
            l = 32;
            break;
          case 536870912:
            l = 268435456;
            break;
          default:
            l = 0;
        }
        l = (l & (r.suspendedLanes | s)) !== 0 ? 0 : l, l !== 0 && l !== i.retryLane && (i.retryLane = l, vn(e, l), Kt(r, e, l, -1));
      }
      return co(), r = Bs(Error(a(421))), ai(e, t, s, r);
    }
    return l.data === "$?" ? (t.flags |= 128, t.child = e.child, t = of.bind(null, e), l._reactRetry = t, null) : (e = i.treeContext, zt = Rn(l.nextSibling), Ct = t, Ue = !0, Wt = null, e !== null && (Lt[Pt++] = hn, Lt[Pt++] = mn, Lt[Pt++] = Kn, hn = e.id, mn = e.overflow, Kn = t), t = Gs(t, r.children), t.flags |= 4096, t);
  }
  function Sa(e, t, n) {
    e.lanes |= t;
    var r = e.alternate;
    r !== null && (r.lanes |= t), Ns(e.return, t, n);
  }
  function Ys(e, t, n, r, l) {
    var i = e.memoizedState;
    i === null ? e.memoizedState = { isBackwards: t, rendering: null, renderingStartTime: 0, last: r, tail: n, tailMode: l } : (i.isBackwards = t, i.rendering = null, i.renderingStartTime = 0, i.last = r, i.tail = n, i.tailMode = l);
  }
  function ja(e, t, n) {
    var r = t.pendingProps, l = r.revealOrder, i = r.tail;
    if (dt(e, t, r.children, n), r = Be.current, (r & 2) !== 0) r = r & 1 | 2, t.flags |= 128;
    else {
      if (e !== null && (e.flags & 128) !== 0) e: for (e = t.child; e !== null; ) {
        if (e.tag === 13) e.memoizedState !== null && Sa(e, n, t);
        else if (e.tag === 19) Sa(e, n, t);
        else if (e.child !== null) {
          e.child.return = e, e = e.child;
          continue;
        }
        if (e === t) break e;
        for (; e.sibling === null; ) {
          if (e.return === null || e.return === t) break e;
          e = e.return;
        }
        e.sibling.return = e.return, e = e.sibling;
      }
      r &= 1;
    }
    if (Ie(Be, r), (t.mode & 1) === 0) t.memoizedState = null;
    else switch (l) {
      case "forwards":
        for (n = t.child, l = null; n !== null; ) e = n.alternate, e !== null && ni(e) === null && (l = n), n = n.sibling;
        n = l, n === null ? (l = t.child, t.child = null) : (l = n.sibling, n.sibling = null), Ys(t, !1, l, n, i);
        break;
      case "backwards":
        for (n = null, l = t.child, t.child = null; l !== null; ) {
          if (e = l.alternate, e !== null && ni(e) === null) {
            t.child = l;
            break;
          }
          e = l.sibling, l.sibling = n, n = l, l = e;
        }
        Ys(t, !0, n, null, i);
        break;
      case "together":
        Ys(t, !1, null, null, void 0);
        break;
      default:
        t.memoizedState = null;
    }
    return t.child;
  }
  function ci(e, t) {
    (t.mode & 1) === 0 && e !== null && (e.alternate = null, t.alternate = null, t.flags |= 2);
  }
  function gn(e, t, n) {
    if (e !== null && (t.dependencies = e.dependencies), Jn |= t.lanes, (n & t.childLanes) === 0) return null;
    if (e !== null && t.child !== e.child) throw Error(a(153));
    if (t.child !== null) {
      for (e = t.child, n = qn(e, e.pendingProps), t.child = n, n.return = t; e.sibling !== null; ) e = e.sibling, n = n.sibling = qn(e, e.pendingProps), n.return = t;
      n.sibling = null;
    }
    return t.child;
  }
  function Gd(e, t, n) {
    switch (t.tag) {
      case 3:
        wa(t), xr();
        break;
      case 5:
        Iu(t);
        break;
      case 1:
        wt(t.type) && Ql(t);
        break;
      case 4:
        zs(t, t.stateNode.containerInfo);
        break;
      case 10:
        var r = t.type._context, l = t.memoizedProps.value;
        Ie(Jl, r._currentValue), r._currentValue = l;
        break;
      case 13:
        if (r = t.memoizedState, r !== null)
          return r.dehydrated !== null ? (Ie(Be, Be.current & 1), t.flags |= 128, null) : (n & t.child.childLanes) !== 0 ? ka(e, t, n) : (Ie(Be, Be.current & 1), e = gn(e, t, n), e !== null ? e.sibling : null);
        Ie(Be, Be.current & 1);
        break;
      case 19:
        if (r = (n & t.childLanes) !== 0, (e.flags & 128) !== 0) {
          if (r) return ja(e, t, n);
          t.flags |= 128;
        }
        if (l = t.memoizedState, l !== null && (l.rendering = null, l.tail = null, l.lastEffect = null), Ie(Be, Be.current), r) break;
        return null;
      case 22:
      case 23:
        return t.lanes = 0, va(e, t, n);
    }
    return gn(e, t, n);
  }
  var Ea, Xs, Na, _a;
  Ea = function(e, t) {
    for (var n = t.child; n !== null; ) {
      if (n.tag === 5 || n.tag === 6) e.appendChild(n.stateNode);
      else if (n.tag !== 4 && n.child !== null) {
        n.child.return = n, n = n.child;
        continue;
      }
      if (n === t) break;
      for (; n.sibling === null; ) {
        if (n.return === null || n.return === t) return;
        n = n.return;
      }
      n.sibling.return = n.return, n = n.sibling;
    }
  }, Xs = function() {
  }, Na = function(e, t, n, r) {
    var l = e.memoizedProps;
    if (l !== r) {
      e = t.stateNode, Xn(en.current);
      var i = null;
      switch (n) {
        case "input":
          l = Ge(e, l), r = Ge(e, r), i = [];
          break;
        case "select":
          l = M({}, l, { value: void 0 }), r = M({}, r, { value: void 0 }), i = [];
          break;
        case "textarea":
          l = Et(e, l), r = Et(e, r), i = [];
          break;
        default:
          typeof l.onClick != "function" && typeof r.onClick == "function" && (e.onclick = Wl);
      }
      an(n, r);
      var s;
      n = null;
      for (w in l) if (!r.hasOwnProperty(w) && l.hasOwnProperty(w) && l[w] != null) if (w === "style") {
        var d = l[w];
        for (s in d) d.hasOwnProperty(s) && (n || (n = {}), n[s] = "");
      } else w !== "dangerouslySetInnerHTML" && w !== "children" && w !== "suppressContentEditableWarning" && w !== "suppressHydrationWarning" && w !== "autoFocus" && (S.hasOwnProperty(w) ? i || (i = []) : (i = i || []).push(w, null));
      for (w in r) {
        var f = r[w];
        if (d = l != null ? l[w] : void 0, r.hasOwnProperty(w) && f !== d && (f != null || d != null)) if (w === "style") if (d) {
          for (s in d) !d.hasOwnProperty(s) || f && f.hasOwnProperty(s) || (n || (n = {}), n[s] = "");
          for (s in f) f.hasOwnProperty(s) && d[s] !== f[s] && (n || (n = {}), n[s] = f[s]);
        } else n || (i || (i = []), i.push(
          w,
          n
        )), n = f;
        else w === "dangerouslySetInnerHTML" ? (f = f ? f.__html : void 0, d = d ? d.__html : void 0, f != null && d !== f && (i = i || []).push(w, f)) : w === "children" ? typeof f != "string" && typeof f != "number" || (i = i || []).push(w, "" + f) : w !== "suppressContentEditableWarning" && w !== "suppressHydrationWarning" && (S.hasOwnProperty(w) ? (f != null && w === "onScroll" && De("scroll", e), i || d === f || (i = [])) : (i = i || []).push(w, f));
      }
      n && (i = i || []).push("style", n);
      var w = i;
      (t.updateQueue = w) && (t.flags |= 4);
    }
  }, _a = function(e, t, n, r) {
    n !== r && (t.flags |= 4);
  };
  function fl(e, t) {
    if (!Ue) switch (e.tailMode) {
      case "hidden":
        t = e.tail;
        for (var n = null; t !== null; ) t.alternate !== null && (n = t), t = t.sibling;
        n === null ? e.tail = null : n.sibling = null;
        break;
      case "collapsed":
        n = e.tail;
        for (var r = null; n !== null; ) n.alternate !== null && (r = n), n = n.sibling;
        r === null ? t || e.tail === null ? e.tail = null : e.tail.sibling = null : r.sibling = null;
    }
  }
  function ut(e) {
    var t = e.alternate !== null && e.alternate.child === e.child, n = 0, r = 0;
    if (t) for (var l = e.child; l !== null; ) n |= l.lanes | l.childLanes, r |= l.subtreeFlags & 14680064, r |= l.flags & 14680064, l.return = e, l = l.sibling;
    else for (l = e.child; l !== null; ) n |= l.lanes | l.childLanes, r |= l.subtreeFlags, r |= l.flags, l.return = e, l = l.sibling;
    return e.subtreeFlags |= r, e.childLanes = n, t;
  }
  function Yd(e, t, n) {
    var r = t.pendingProps;
    switch (gs(t), t.tag) {
      case 2:
      case 16:
      case 15:
      case 0:
      case 11:
      case 7:
      case 8:
      case 12:
      case 9:
      case 14:
        return ut(t), null;
      case 1:
        return wt(t.type) && Vl(), ut(t), null;
      case 3:
        return r = t.stateNode, Er(), $e(gt), $e(st), Ps(), r.pendingContext && (r.context = r.pendingContext, r.pendingContext = null), (e === null || e.child === null) && (Xl(t) ? t.flags |= 4 : e === null || e.memoizedState.isDehydrated && (t.flags & 256) === 0 || (t.flags |= 1024, Wt !== null && (oo(Wt), Wt = null))), Xs(e, t), ut(t), null;
      case 5:
        Rs(t);
        var l = Xn(ol.current);
        if (n = t.type, e !== null && t.stateNode != null) Na(e, t, n, r, l), e.ref !== t.ref && (t.flags |= 512, t.flags |= 2097152);
        else {
          if (!r) {
            if (t.stateNode === null) throw Error(a(166));
            return ut(t), null;
          }
          if (e = Xn(en.current), Xl(t)) {
            r = t.stateNode, n = t.type;
            var i = t.memoizedProps;
            switch (r[bt] = t, r[nl] = i, e = (t.mode & 1) !== 0, n) {
              case "dialog":
                De("cancel", r), De("close", r);
                break;
              case "iframe":
              case "object":
              case "embed":
                De("load", r);
                break;
              case "video":
              case "audio":
                for (l = 0; l < br.length; l++) De(br[l], r);
                break;
              case "source":
                De("error", r);
                break;
              case "img":
              case "image":
              case "link":
                De(
                  "error",
                  r
                ), De("load", r);
                break;
              case "details":
                De("toggle", r);
                break;
              case "input":
                Ce(r, i), De("invalid", r);
                break;
              case "select":
                r._wrapperState = { wasMultiple: !!i.multiple }, De("invalid", r);
                break;
              case "textarea":
                It(r, i), De("invalid", r);
            }
            an(n, i), l = null;
            for (var s in i) if (i.hasOwnProperty(s)) {
              var d = i[s];
              s === "children" ? typeof d == "string" ? r.textContent !== d && (i.suppressHydrationWarning !== !0 && Bl(r.textContent, d, e), l = ["children", d]) : typeof d == "number" && r.textContent !== "" + d && (i.suppressHydrationWarning !== !0 && Bl(
                r.textContent,
                d,
                e
              ), l = ["children", "" + d]) : S.hasOwnProperty(s) && d != null && s === "onScroll" && De("scroll", r);
            }
            switch (n) {
              case "input":
                de(r), tt(r, i, !0);
                break;
              case "textarea":
                de(r), sn(r);
                break;
              case "select":
              case "option":
                break;
              default:
                typeof i.onClick == "function" && (r.onclick = Wl);
            }
            r = l, t.updateQueue = r, r !== null && (t.flags |= 4);
          } else {
            s = l.nodeType === 9 ? l : l.ownerDocument, e === "http://www.w3.org/1999/xhtml" && (e = ht(n)), e === "http://www.w3.org/1999/xhtml" ? n === "script" ? (e = s.createElement("div"), e.innerHTML = "<script><\/script>", e = e.removeChild(e.firstChild)) : typeof r.is == "string" ? e = s.createElement(n, { is: r.is }) : (e = s.createElement(n), n === "select" && (s = e, r.multiple ? s.multiple = !0 : r.size && (s.size = r.size))) : e = s.createElementNS(e, n), e[bt] = t, e[nl] = r, Ea(e, t, !1, !1), t.stateNode = e;
            e: {
              switch (s = cn(n, r), n) {
                case "dialog":
                  De("cancel", e), De("close", e), l = r;
                  break;
                case "iframe":
                case "object":
                case "embed":
                  De("load", e), l = r;
                  break;
                case "video":
                case "audio":
                  for (l = 0; l < br.length; l++) De(br[l], e);
                  l = r;
                  break;
                case "source":
                  De("error", e), l = r;
                  break;
                case "img":
                case "image":
                case "link":
                  De(
                    "error",
                    e
                  ), De("load", e), l = r;
                  break;
                case "details":
                  De("toggle", e), l = r;
                  break;
                case "input":
                  Ce(e, r), l = Ge(e, r), De("invalid", e);
                  break;
                case "option":
                  l = r;
                  break;
                case "select":
                  e._wrapperState = { wasMultiple: !!r.multiple }, l = M({}, r, { value: void 0 }), De("invalid", e);
                  break;
                case "textarea":
                  It(e, r), l = Et(e, r), De("invalid", e);
                  break;
                default:
                  l = r;
              }
              an(n, l), d = l;
              for (i in d) if (d.hasOwnProperty(i)) {
                var f = d[i];
                i === "style" ? un(e, f) : i === "dangerouslySetInnerHTML" ? (f = f ? f.__html : void 0, f != null && xn(e, f)) : i === "children" ? typeof f == "string" ? (n !== "textarea" || f !== "") && nt(e, f) : typeof f == "number" && nt(e, "" + f) : i !== "suppressContentEditableWarning" && i !== "suppressHydrationWarning" && i !== "autoFocus" && (S.hasOwnProperty(i) ? f != null && i === "onScroll" && De("scroll", e) : f != null && _e(e, i, f, s));
              }
              switch (n) {
                case "input":
                  de(e), tt(e, r, !1);
                  break;
                case "textarea":
                  de(e), sn(e);
                  break;
                case "option":
                  r.value != null && e.setAttribute("value", "" + re(r.value));
                  break;
                case "select":
                  e.multiple = !!r.multiple, i = r.value, i != null ? pt(e, !!r.multiple, i, !1) : r.defaultValue != null && pt(
                    e,
                    !!r.multiple,
                    r.defaultValue,
                    !0
                  );
                  break;
                default:
                  typeof l.onClick == "function" && (e.onclick = Wl);
              }
              switch (n) {
                case "button":
                case "input":
                case "select":
                case "textarea":
                  r = !!r.autoFocus;
                  break e;
                case "img":
                  r = !0;
                  break e;
                default:
                  r = !1;
              }
            }
            r && (t.flags |= 4);
          }
          t.ref !== null && (t.flags |= 512, t.flags |= 2097152);
        }
        return ut(t), null;
      case 6:
        if (e && t.stateNode != null) _a(e, t, e.memoizedProps, r);
        else {
          if (typeof r != "string" && t.stateNode === null) throw Error(a(166));
          if (n = Xn(ol.current), Xn(en.current), Xl(t)) {
            if (r = t.stateNode, n = t.memoizedProps, r[bt] = t, (i = r.nodeValue !== n) && (e = Ct, e !== null)) switch (e.tag) {
              case 3:
                Bl(r.nodeValue, n, (e.mode & 1) !== 0);
                break;
              case 5:
                e.memoizedProps.suppressHydrationWarning !== !0 && Bl(r.nodeValue, n, (e.mode & 1) !== 0);
            }
            i && (t.flags |= 4);
          } else r = (n.nodeType === 9 ? n : n.ownerDocument).createTextNode(r), r[bt] = t, t.stateNode = r;
        }
        return ut(t), null;
      case 13:
        if ($e(Be), r = t.memoizedState, e === null || e.memoizedState !== null && e.memoizedState.dehydrated !== null) {
          if (Ue && zt !== null && (t.mode & 1) !== 0 && (t.flags & 128) === 0) Ru(), xr(), t.flags |= 98560, i = !1;
          else if (i = Xl(t), r !== null && r.dehydrated !== null) {
            if (e === null) {
              if (!i) throw Error(a(318));
              if (i = t.memoizedState, i = i !== null ? i.dehydrated : null, !i) throw Error(a(317));
              i[bt] = t;
            } else xr(), (t.flags & 128) === 0 && (t.memoizedState = null), t.flags |= 4;
            ut(t), i = !1;
          } else Wt !== null && (oo(Wt), Wt = null), i = !0;
          if (!i) return t.flags & 65536 ? t : null;
        }
        return (t.flags & 128) !== 0 ? (t.lanes = n, t) : (r = r !== null, r !== (e !== null && e.memoizedState !== null) && r && (t.child.flags |= 8192, (t.mode & 1) !== 0 && (e === null || (Be.current & 1) !== 0 ? Xe === 0 && (Xe = 3) : co())), t.updateQueue !== null && (t.flags |= 4), ut(t), null);
      case 4:
        return Er(), Xs(e, t), e === null && el(t.stateNode.containerInfo), ut(t), null;
      case 10:
        return Es(t.type._context), ut(t), null;
      case 17:
        return wt(t.type) && Vl(), ut(t), null;
      case 19:
        if ($e(Be), i = t.memoizedState, i === null) return ut(t), null;
        if (r = (t.flags & 128) !== 0, s = i.rendering, s === null) if (r) fl(i, !1);
        else {
          if (Xe !== 0 || e !== null && (e.flags & 128) !== 0) for (e = t.child; e !== null; ) {
            if (s = ni(e), s !== null) {
              for (t.flags |= 128, fl(i, !1), r = s.updateQueue, r !== null && (t.updateQueue = r, t.flags |= 4), t.subtreeFlags = 0, r = n, n = t.child; n !== null; ) i = n, e = r, i.flags &= 14680066, s = i.alternate, s === null ? (i.childLanes = 0, i.lanes = e, i.child = null, i.subtreeFlags = 0, i.memoizedProps = null, i.memoizedState = null, i.updateQueue = null, i.dependencies = null, i.stateNode = null) : (i.childLanes = s.childLanes, i.lanes = s.lanes, i.child = s.child, i.subtreeFlags = 0, i.deletions = null, i.memoizedProps = s.memoizedProps, i.memoizedState = s.memoizedState, i.updateQueue = s.updateQueue, i.type = s.type, e = s.dependencies, i.dependencies = e === null ? null : { lanes: e.lanes, firstContext: e.firstContext }), n = n.sibling;
              return Ie(Be, Be.current & 1 | 2), t.child;
            }
            e = e.sibling;
          }
          i.tail !== null && Ve() > zr && (t.flags |= 128, r = !0, fl(i, !1), t.lanes = 4194304);
        }
        else {
          if (!r) if (e = ni(s), e !== null) {
            if (t.flags |= 128, r = !0, n = e.updateQueue, n !== null && (t.updateQueue = n, t.flags |= 4), fl(i, !0), i.tail === null && i.tailMode === "hidden" && !s.alternate && !Ue) return ut(t), null;
          } else 2 * Ve() - i.renderingStartTime > zr && n !== 1073741824 && (t.flags |= 128, r = !0, fl(i, !1), t.lanes = 4194304);
          i.isBackwards ? (s.sibling = t.child, t.child = s) : (n = i.last, n !== null ? n.sibling = s : t.child = s, i.last = s);
        }
        return i.tail !== null ? (t = i.tail, i.rendering = t, i.tail = t.sibling, i.renderingStartTime = Ve(), t.sibling = null, n = Be.current, Ie(Be, r ? n & 1 | 2 : n & 1), t) : (ut(t), null);
      case 22:
      case 23:
        return ao(), r = t.memoizedState !== null, e !== null && e.memoizedState !== null !== r && (t.flags |= 8192), r && (t.mode & 1) !== 0 ? (Rt & 1073741824) !== 0 && (ut(t), t.subtreeFlags & 6 && (t.flags |= 8192)) : ut(t), null;
      case 24:
        return null;
      case 25:
        return null;
    }
    throw Error(a(156, t.tag));
  }
  function Xd(e, t) {
    switch (gs(t), t.tag) {
      case 1:
        return wt(t.type) && Vl(), e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, t) : null;
      case 3:
        return Er(), $e(gt), $e(st), Ps(), e = t.flags, (e & 65536) !== 0 && (e & 128) === 0 ? (t.flags = e & -65537 | 128, t) : null;
      case 5:
        return Rs(t), null;
      case 13:
        if ($e(Be), e = t.memoizedState, e !== null && e.dehydrated !== null) {
          if (t.alternate === null) throw Error(a(340));
          xr();
        }
        return e = t.flags, e & 65536 ? (t.flags = e & -65537 | 128, t) : null;
      case 19:
        return $e(Be), null;
      case 4:
        return Er(), null;
      case 10:
        return Es(t.type._context), null;
      case 22:
      case 23:
        return ao(), null;
      case 24:
        return null;
      default:
        return null;
    }
  }
  var di = !1, at = !1, Zd = typeof WeakSet == "function" ? WeakSet : Set, q = null;
  function _r(e, t) {
    var n = e.ref;
    if (n !== null) if (typeof n == "function") try {
      n(null);
    } catch (r) {
      He(e, t, r);
    }
    else n.current = null;
  }
  function Zs(e, t, n) {
    try {
      n();
    } catch (r) {
      He(e, t, r);
    }
  }
  var Ca = !1;
  function Jd(e, t) {
    if (as = Pl, e = iu(), ts(e)) {
      if ("selectionStart" in e) var n = { start: e.selectionStart, end: e.selectionEnd };
      else e: {
        n = (n = e.ownerDocument) && n.defaultView || window;
        var r = n.getSelection && n.getSelection();
        if (r && r.rangeCount !== 0) {
          n = r.anchorNode;
          var l = r.anchorOffset, i = r.focusNode;
          r = r.focusOffset;
          try {
            n.nodeType, i.nodeType;
          } catch {
            n = null;
            break e;
          }
          var s = 0, d = -1, f = -1, w = 0, _ = 0, z = e, N = null;
          t: for (; ; ) {
            for (var $; z !== n || l !== 0 && z.nodeType !== 3 || (d = s + l), z !== i || r !== 0 && z.nodeType !== 3 || (f = s + r), z.nodeType === 3 && (s += z.nodeValue.length), ($ = z.firstChild) !== null; )
              N = z, z = $;
            for (; ; ) {
              if (z === e) break t;
              if (N === n && ++w === l && (d = s), N === i && ++_ === r && (f = s), ($ = z.nextSibling) !== null) break;
              z = N, N = z.parentNode;
            }
            z = $;
          }
          n = d === -1 || f === -1 ? null : { start: d, end: f };
        } else n = null;
      }
      n = n || { start: 0, end: 0 };
    } else n = null;
    for (cs = { focusedElem: e, selectionRange: n }, Pl = !1, q = t; q !== null; ) if (t = q, e = t.child, (t.subtreeFlags & 1028) !== 0 && e !== null) e.return = t, q = e;
    else for (; q !== null; ) {
      t = q;
      try {
        var U = t.alternate;
        if ((t.flags & 1024) !== 0) switch (t.tag) {
          case 0:
          case 11:
          case 15:
            break;
          case 1:
            if (U !== null) {
              var W = U.memoizedProps, Qe = U.memoizedState, v = t.stateNode, h = v.getSnapshotBeforeUpdate(t.elementType === t.type ? W : Ht(t.type, W), Qe);
              v.__reactInternalSnapshotBeforeUpdate = h;
            }
            break;
          case 3:
            var g = t.stateNode.containerInfo;
            g.nodeType === 1 ? g.textContent = "" : g.nodeType === 9 && g.documentElement && g.removeChild(g.documentElement);
            break;
          case 5:
          case 6:
          case 4:
          case 17:
            break;
          default:
            throw Error(a(163));
        }
      } catch (R) {
        He(t, t.return, R);
      }
      if (e = t.sibling, e !== null) {
        e.return = t.return, q = e;
        break;
      }
      q = t.return;
    }
    return U = Ca, Ca = !1, U;
  }
  function pl(e, t, n) {
    var r = t.updateQueue;
    if (r = r !== null ? r.lastEffect : null, r !== null) {
      var l = r = r.next;
      do {
        if ((l.tag & e) === e) {
          var i = l.destroy;
          l.destroy = void 0, i !== void 0 && Zs(t, n, i);
        }
        l = l.next;
      } while (l !== r);
    }
  }
  function fi(e, t) {
    if (t = t.updateQueue, t = t !== null ? t.lastEffect : null, t !== null) {
      var n = t = t.next;
      do {
        if ((n.tag & e) === e) {
          var r = n.create;
          n.destroy = r();
        }
        n = n.next;
      } while (n !== t);
    }
  }
  function Js(e) {
    var t = e.ref;
    if (t !== null) {
      var n = e.stateNode;
      switch (e.tag) {
        case 5:
          e = n;
          break;
        default:
          e = n;
      }
      typeof t == "function" ? t(e) : t.current = e;
    }
  }
  function za(e) {
    var t = e.alternate;
    t !== null && (e.alternate = null, za(t)), e.child = null, e.deletions = null, e.sibling = null, e.tag === 5 && (t = e.stateNode, t !== null && (delete t[bt], delete t[nl], delete t[hs], delete t[Ad], delete t[Od])), e.stateNode = null, e.return = null, e.dependencies = null, e.memoizedProps = null, e.memoizedState = null, e.pendingProps = null, e.stateNode = null, e.updateQueue = null;
  }
  function Ra(e) {
    return e.tag === 5 || e.tag === 3 || e.tag === 4;
  }
  function La(e) {
    e: for (; ; ) {
      for (; e.sibling === null; ) {
        if (e.return === null || Ra(e.return)) return null;
        e = e.return;
      }
      for (e.sibling.return = e.return, e = e.sibling; e.tag !== 5 && e.tag !== 6 && e.tag !== 18; ) {
        if (e.flags & 2 || e.child === null || e.tag === 4) continue e;
        e.child.return = e, e = e.child;
      }
      if (!(e.flags & 2)) return e.stateNode;
    }
  }
  function bs(e, t, n) {
    var r = e.tag;
    if (r === 5 || r === 6) e = e.stateNode, t ? n.nodeType === 8 ? n.parentNode.insertBefore(e, t) : n.insertBefore(e, t) : (n.nodeType === 8 ? (t = n.parentNode, t.insertBefore(e, n)) : (t = n, t.appendChild(e)), n = n._reactRootContainer, n != null || t.onclick !== null || (t.onclick = Wl));
    else if (r !== 4 && (e = e.child, e !== null)) for (bs(e, t, n), e = e.sibling; e !== null; ) bs(e, t, n), e = e.sibling;
  }
  function eo(e, t, n) {
    var r = e.tag;
    if (r === 5 || r === 6) e = e.stateNode, t ? n.insertBefore(e, t) : n.appendChild(e);
    else if (r !== 4 && (e = e.child, e !== null)) for (eo(e, t, n), e = e.sibling; e !== null; ) eo(e, t, n), e = e.sibling;
  }
  var lt = null, Vt = !1;
  function On(e, t, n) {
    for (n = n.child; n !== null; ) Pa(e, t, n), n = n.sibling;
  }
  function Pa(e, t, n) {
    if (Jt && typeof Jt.onCommitFiberUnmount == "function") try {
      Jt.onCommitFiberUnmount(Nl, n);
    } catch {
    }
    switch (n.tag) {
      case 5:
        at || _r(n, t);
      case 6:
        var r = lt, l = Vt;
        lt = null, On(e, t, n), lt = r, Vt = l, lt !== null && (Vt ? (e = lt, n = n.stateNode, e.nodeType === 8 ? e.parentNode.removeChild(n) : e.removeChild(n)) : lt.removeChild(n.stateNode));
        break;
      case 18:
        lt !== null && (Vt ? (e = lt, n = n.stateNode, e.nodeType === 8 ? ps(e.parentNode, n) : e.nodeType === 1 && ps(e, n), Vr(e)) : ps(lt, n.stateNode));
        break;
      case 4:
        r = lt, l = Vt, lt = n.stateNode.containerInfo, Vt = !0, On(e, t, n), lt = r, Vt = l;
        break;
      case 0:
      case 11:
      case 14:
      case 15:
        if (!at && (r = n.updateQueue, r !== null && (r = r.lastEffect, r !== null))) {
          l = r = r.next;
          do {
            var i = l, s = i.destroy;
            i = i.tag, s !== void 0 && ((i & 2) !== 0 || (i & 4) !== 0) && Zs(n, t, s), l = l.next;
          } while (l !== r);
        }
        On(e, t, n);
        break;
      case 1:
        if (!at && (_r(n, t), r = n.stateNode, typeof r.componentWillUnmount == "function")) try {
          r.props = n.memoizedProps, r.state = n.memoizedState, r.componentWillUnmount();
        } catch (d) {
          He(n, t, d);
        }
        On(e, t, n);
        break;
      case 21:
        On(e, t, n);
        break;
      case 22:
        n.mode & 1 ? (at = (r = at) || n.memoizedState !== null, On(e, t, n), at = r) : On(e, t, n);
        break;
      default:
        On(e, t, n);
    }
  }
  function Ta(e) {
    var t = e.updateQueue;
    if (t !== null) {
      e.updateQueue = null;
      var n = e.stateNode;
      n === null && (n = e.stateNode = new Zd()), t.forEach(function(r) {
        var l = uf.bind(null, e, r);
        n.has(r) || (n.add(r), r.then(l, l));
      });
    }
  }
  function Qt(e, t) {
    var n = t.deletions;
    if (n !== null) for (var r = 0; r < n.length; r++) {
      var l = n[r];
      try {
        var i = e, s = t, d = s;
        e: for (; d !== null; ) {
          switch (d.tag) {
            case 5:
              lt = d.stateNode, Vt = !1;
              break e;
            case 3:
              lt = d.stateNode.containerInfo, Vt = !0;
              break e;
            case 4:
              lt = d.stateNode.containerInfo, Vt = !0;
              break e;
          }
          d = d.return;
        }
        if (lt === null) throw Error(a(160));
        Pa(i, s, l), lt = null, Vt = !1;
        var f = l.alternate;
        f !== null && (f.return = null), l.return = null;
      } catch (w) {
        He(l, t, w);
      }
    }
    if (t.subtreeFlags & 12854) for (t = t.child; t !== null; ) Ma(t, e), t = t.sibling;
  }
  function Ma(e, t) {
    var n = e.alternate, r = e.flags;
    switch (e.tag) {
      case 0:
      case 11:
      case 14:
      case 15:
        if (Qt(t, e), nn(e), r & 4) {
          try {
            pl(3, e, e.return), fi(3, e);
          } catch (W) {
            He(e, e.return, W);
          }
          try {
            pl(5, e, e.return);
          } catch (W) {
            He(e, e.return, W);
          }
        }
        break;
      case 1:
        Qt(t, e), nn(e), r & 512 && n !== null && _r(n, n.return);
        break;
      case 5:
        if (Qt(t, e), nn(e), r & 512 && n !== null && _r(n, n.return), e.flags & 32) {
          var l = e.stateNode;
          try {
            nt(l, "");
          } catch (W) {
            He(e, e.return, W);
          }
        }
        if (r & 4 && (l = e.stateNode, l != null)) {
          var i = e.memoizedProps, s = n !== null ? n.memoizedProps : i, d = e.type, f = e.updateQueue;
          if (e.updateQueue = null, f !== null) try {
            d === "input" && i.type === "radio" && i.name != null && ln(l, i), cn(d, s);
            var w = cn(d, i);
            for (s = 0; s < f.length; s += 2) {
              var _ = f[s], z = f[s + 1];
              _ === "style" ? un(l, z) : _ === "dangerouslySetInnerHTML" ? xn(l, z) : _ === "children" ? nt(l, z) : _e(l, _, z, w);
            }
            switch (d) {
              case "input":
                Oe(l, i);
                break;
              case "textarea":
                Dt(l, i);
                break;
              case "select":
                var N = l._wrapperState.wasMultiple;
                l._wrapperState.wasMultiple = !!i.multiple;
                var $ = i.value;
                $ != null ? pt(l, !!i.multiple, $, !1) : N !== !!i.multiple && (i.defaultValue != null ? pt(
                  l,
                  !!i.multiple,
                  i.defaultValue,
                  !0
                ) : pt(l, !!i.multiple, i.multiple ? [] : "", !1));
            }
            l[nl] = i;
          } catch (W) {
            He(e, e.return, W);
          }
        }
        break;
      case 6:
        if (Qt(t, e), nn(e), r & 4) {
          if (e.stateNode === null) throw Error(a(162));
          l = e.stateNode, i = e.memoizedProps;
          try {
            l.nodeValue = i;
          } catch (W) {
            He(e, e.return, W);
          }
        }
        break;
      case 3:
        if (Qt(t, e), nn(e), r & 4 && n !== null && n.memoizedState.isDehydrated) try {
          Vr(t.containerInfo);
        } catch (W) {
          He(e, e.return, W);
        }
        break;
      case 4:
        Qt(t, e), nn(e);
        break;
      case 13:
        Qt(t, e), nn(e), l = e.child, l.flags & 8192 && (i = l.memoizedState !== null, l.stateNode.isHidden = i, !i || l.alternate !== null && l.alternate.memoizedState !== null || (ro = Ve())), r & 4 && Ta(e);
        break;
      case 22:
        if (_ = n !== null && n.memoizedState !== null, e.mode & 1 ? (at = (w = at) || _, Qt(t, e), at = w) : Qt(t, e), nn(e), r & 8192) {
          if (w = e.memoizedState !== null, (e.stateNode.isHidden = w) && !_ && (e.mode & 1) !== 0) for (q = e, _ = e.child; _ !== null; ) {
            for (z = q = _; q !== null; ) {
              switch (N = q, $ = N.child, N.tag) {
                case 0:
                case 11:
                case 14:
                case 15:
                  pl(4, N, N.return);
                  break;
                case 1:
                  _r(N, N.return);
                  var U = N.stateNode;
                  if (typeof U.componentWillUnmount == "function") {
                    r = N, n = N.return;
                    try {
                      t = r, U.props = t.memoizedProps, U.state = t.memoizedState, U.componentWillUnmount();
                    } catch (W) {
                      He(r, n, W);
                    }
                  }
                  break;
                case 5:
                  _r(N, N.return);
                  break;
                case 22:
                  if (N.memoizedState !== null) {
                    Fa(z);
                    continue;
                  }
              }
              $ !== null ? ($.return = N, q = $) : Fa(z);
            }
            _ = _.sibling;
          }
          e: for (_ = null, z = e; ; ) {
            if (z.tag === 5) {
              if (_ === null) {
                _ = z;
                try {
                  l = z.stateNode, w ? (i = l.style, typeof i.setProperty == "function" ? i.setProperty("display", "none", "important") : i.display = "none") : (d = z.stateNode, f = z.memoizedProps.style, s = f != null && f.hasOwnProperty("display") ? f.display : null, d.style.display = Ar("display", s));
                } catch (W) {
                  He(e, e.return, W);
                }
              }
            } else if (z.tag === 6) {
              if (_ === null) try {
                z.stateNode.nodeValue = w ? "" : z.memoizedProps;
              } catch (W) {
                He(e, e.return, W);
              }
            } else if ((z.tag !== 22 && z.tag !== 23 || z.memoizedState === null || z === e) && z.child !== null) {
              z.child.return = z, z = z.child;
              continue;
            }
            if (z === e) break e;
            for (; z.sibling === null; ) {
              if (z.return === null || z.return === e) break e;
              _ === z && (_ = null), z = z.return;
            }
            _ === z && (_ = null), z.sibling.return = z.return, z = z.sibling;
          }
        }
        break;
      case 19:
        Qt(t, e), nn(e), r & 4 && Ta(e);
        break;
      case 21:
        break;
      default:
        Qt(
          t,
          e
        ), nn(e);
    }
  }
  function nn(e) {
    var t = e.flags;
    if (t & 2) {
      try {
        e: {
          for (var n = e.return; n !== null; ) {
            if (Ra(n)) {
              var r = n;
              break e;
            }
            n = n.return;
          }
          throw Error(a(160));
        }
        switch (r.tag) {
          case 5:
            var l = r.stateNode;
            r.flags & 32 && (nt(l, ""), r.flags &= -33);
            var i = La(e);
            eo(e, i, l);
            break;
          case 3:
          case 4:
            var s = r.stateNode.containerInfo, d = La(e);
            bs(e, d, s);
            break;
          default:
            throw Error(a(161));
        }
      } catch (f) {
        He(e, e.return, f);
      }
      e.flags &= -3;
    }
    t & 4096 && (e.flags &= -4097);
  }
  function bd(e, t, n) {
    q = e, Aa(e);
  }
  function Aa(e, t, n) {
    for (var r = (e.mode & 1) !== 0; q !== null; ) {
      var l = q, i = l.child;
      if (l.tag === 22 && r) {
        var s = l.memoizedState !== null || di;
        if (!s) {
          var d = l.alternate, f = d !== null && d.memoizedState !== null || at;
          d = di;
          var w = at;
          if (di = s, (at = f) && !w) for (q = l; q !== null; ) s = q, f = s.child, s.tag === 22 && s.memoizedState !== null ? Ia(l) : f !== null ? (f.return = s, q = f) : Ia(l);
          for (; i !== null; ) q = i, Aa(i), i = i.sibling;
          q = l, di = d, at = w;
        }
        Oa(e);
      } else (l.subtreeFlags & 8772) !== 0 && i !== null ? (i.return = l, q = i) : Oa(e);
    }
  }
  function Oa(e) {
    for (; q !== null; ) {
      var t = q;
      if ((t.flags & 8772) !== 0) {
        var n = t.alternate;
        try {
          if ((t.flags & 8772) !== 0) switch (t.tag) {
            case 0:
            case 11:
            case 15:
              at || fi(5, t);
              break;
            case 1:
              var r = t.stateNode;
              if (t.flags & 4 && !at) if (n === null) r.componentDidMount();
              else {
                var l = t.elementType === t.type ? n.memoizedProps : Ht(t.type, n.memoizedProps);
                r.componentDidUpdate(l, n.memoizedState, r.__reactInternalSnapshotBeforeUpdate);
              }
              var i = t.updateQueue;
              i !== null && Fu(t, i, r);
              break;
            case 3:
              var s = t.updateQueue;
              if (s !== null) {
                if (n = null, t.child !== null) switch (t.child.tag) {
                  case 5:
                    n = t.child.stateNode;
                    break;
                  case 1:
                    n = t.child.stateNode;
                }
                Fu(t, s, n);
              }
              break;
            case 5:
              var d = t.stateNode;
              if (n === null && t.flags & 4) {
                n = d;
                var f = t.memoizedProps;
                switch (t.type) {
                  case "button":
                  case "input":
                  case "select":
                  case "textarea":
                    f.autoFocus && n.focus();
                    break;
                  case "img":
                    f.src && (n.src = f.src);
                }
              }
              break;
            case 6:
              break;
            case 4:
              break;
            case 12:
              break;
            case 13:
              if (t.memoizedState === null) {
                var w = t.alternate;
                if (w !== null) {
                  var _ = w.memoizedState;
                  if (_ !== null) {
                    var z = _.dehydrated;
                    z !== null && Vr(z);
                  }
                }
              }
              break;
            case 19:
            case 17:
            case 21:
            case 22:
            case 23:
            case 25:
              break;
            default:
              throw Error(a(163));
          }
          at || t.flags & 512 && Js(t);
        } catch (N) {
          He(t, t.return, N);
        }
      }
      if (t === e) {
        q = null;
        break;
      }
      if (n = t.sibling, n !== null) {
        n.return = t.return, q = n;
        break;
      }
      q = t.return;
    }
  }
  function Fa(e) {
    for (; q !== null; ) {
      var t = q;
      if (t === e) {
        q = null;
        break;
      }
      var n = t.sibling;
      if (n !== null) {
        n.return = t.return, q = n;
        break;
      }
      q = t.return;
    }
  }
  function Ia(e) {
    for (; q !== null; ) {
      var t = q;
      try {
        switch (t.tag) {
          case 0:
          case 11:
          case 15:
            var n = t.return;
            try {
              fi(4, t);
            } catch (f) {
              He(t, n, f);
            }
            break;
          case 1:
            var r = t.stateNode;
            if (typeof r.componentDidMount == "function") {
              var l = t.return;
              try {
                r.componentDidMount();
              } catch (f) {
                He(t, l, f);
              }
            }
            var i = t.return;
            try {
              Js(t);
            } catch (f) {
              He(t, i, f);
            }
            break;
          case 5:
            var s = t.return;
            try {
              Js(t);
            } catch (f) {
              He(t, s, f);
            }
        }
      } catch (f) {
        He(t, t.return, f);
      }
      if (t === e) {
        q = null;
        break;
      }
      var d = t.sibling;
      if (d !== null) {
        d.return = t.return, q = d;
        break;
      }
      q = t.return;
    }
  }
  var ef = Math.ceil, pi = ee.ReactCurrentDispatcher, to = ee.ReactCurrentOwner, At = ee.ReactCurrentBatchConfig, je = 0, be = null, Ke = null, it = 0, Rt = 0, Cr = Ln(0), Xe = 0, hl = null, Jn = 0, hi = 0, no = 0, ml = null, kt = null, ro = 0, zr = 1 / 0, wn = null, mi = !1, lo = null, Fn = null, vi = !1, In = null, yi = 0, vl = 0, io = null, gi = -1, wi = 0;
  function ft() {
    return (je & 6) !== 0 ? Ve() : gi !== -1 ? gi : gi = Ve();
  }
  function Dn(e) {
    return (e.mode & 1) === 0 ? 1 : (je & 2) !== 0 && it !== 0 ? it & -it : Id.transition !== null ? (wi === 0 && (wi = Lo()), wi) : (e = Pe, e !== 0 || (e = window.event, e = e === void 0 ? 16 : $o(e.type)), e);
  }
  function Kt(e, t, n, r) {
    if (50 < vl) throw vl = 0, io = null, Error(a(185));
    qr(e, n, r), ((je & 2) === 0 || e !== be) && (e === be && ((je & 2) === 0 && (hi |= n), Xe === 4 && $n(e, it)), St(e, r), n === 1 && je === 0 && (t.mode & 1) === 0 && (zr = Ve() + 500, Kl && Tn()));
  }
  function St(e, t) {
    var n = e.callbackNode;
    Ic(e, t);
    var r = zl(e, e === be ? it : 0);
    if (r === 0) n !== null && Le(n), e.callbackNode = null, e.callbackPriority = 0;
    else if (t = r & -r, e.callbackPriority !== t) {
      if (n != null && Le(n), t === 1) e.tag === 0 ? Fd($a.bind(null, e)) : Eu($a.bind(null, e)), Td(function() {
        (je & 6) === 0 && Tn();
      }), n = null;
      else {
        switch (Po(r)) {
          case 1:
            n = Di;
            break;
          case 4:
            n = zo;
            break;
          case 16:
            n = El;
            break;
          case 536870912:
            n = Ro;
            break;
          default:
            n = El;
        }
        n = Ka(n, Da.bind(null, e));
      }
      e.callbackPriority = t, e.callbackNode = n;
    }
  }
  function Da(e, t) {
    if (gi = -1, wi = 0, (je & 6) !== 0) throw Error(a(327));
    var n = e.callbackNode;
    if (Rr() && e.callbackNode !== n) return null;
    var r = zl(e, e === be ? it : 0);
    if (r === 0) return null;
    if ((r & 30) !== 0 || (r & e.expiredLanes) !== 0 || t) t = xi(e, r);
    else {
      t = r;
      var l = je;
      je |= 2;
      var i = Ua();
      (be !== e || it !== t) && (wn = null, zr = Ve() + 500, er(e, t));
      do
        try {
          rf();
          break;
        } catch (d) {
          qa(e, d);
        }
      while (!0);
      js(), pi.current = i, je = l, Ke !== null ? t = 0 : (be = null, it = 0, t = Xe);
    }
    if (t !== 0) {
      if (t === 2 && (l = $i(e), l !== 0 && (r = l, t = so(e, l))), t === 1) throw n = hl, er(e, 0), $n(e, r), St(e, Ve()), n;
      if (t === 6) $n(e, r);
      else {
        if (l = e.current.alternate, (r & 30) === 0 && !tf(l) && (t = xi(e, r), t === 2 && (i = $i(e), i !== 0 && (r = i, t = so(e, i))), t === 1)) throw n = hl, er(e, 0), $n(e, r), St(e, Ve()), n;
        switch (e.finishedWork = l, e.finishedLanes = r, t) {
          case 0:
          case 1:
            throw Error(a(345));
          case 2:
            tr(e, kt, wn);
            break;
          case 3:
            if ($n(e, r), (r & 130023424) === r && (t = ro + 500 - Ve(), 10 < t)) {
              if (zl(e, 0) !== 0) break;
              if (l = e.suspendedLanes, (l & r) !== r) {
                ft(), e.pingedLanes |= e.suspendedLanes & l;
                break;
              }
              e.timeoutHandle = fs(tr.bind(null, e, kt, wn), t);
              break;
            }
            tr(e, kt, wn);
            break;
          case 4:
            if ($n(e, r), (r & 4194240) === r) break;
            for (t = e.eventTimes, l = -1; 0 < r; ) {
              var s = 31 - Ut(r);
              i = 1 << s, s = t[s], s > l && (l = s), r &= ~i;
            }
            if (r = l, r = Ve() - r, r = (120 > r ? 120 : 480 > r ? 480 : 1080 > r ? 1080 : 1920 > r ? 1920 : 3e3 > r ? 3e3 : 4320 > r ? 4320 : 1960 * ef(r / 1960)) - r, 10 < r) {
              e.timeoutHandle = fs(tr.bind(null, e, kt, wn), r);
              break;
            }
            tr(e, kt, wn);
            break;
          case 5:
            tr(e, kt, wn);
            break;
          default:
            throw Error(a(329));
        }
      }
    }
    return St(e, Ve()), e.callbackNode === n ? Da.bind(null, e) : null;
  }
  function so(e, t) {
    var n = ml;
    return e.current.memoizedState.isDehydrated && (er(e, t).flags |= 256), e = xi(e, t), e !== 2 && (t = kt, kt = n, t !== null && oo(t)), e;
  }
  function oo(e) {
    kt === null ? kt = e : kt.push.apply(kt, e);
  }
  function tf(e) {
    for (var t = e; ; ) {
      if (t.flags & 16384) {
        var n = t.updateQueue;
        if (n !== null && (n = n.stores, n !== null)) for (var r = 0; r < n.length; r++) {
          var l = n[r], i = l.getSnapshot;
          l = l.value;
          try {
            if (!Bt(i(), l)) return !1;
          } catch {
            return !1;
          }
        }
      }
      if (n = t.child, t.subtreeFlags & 16384 && n !== null) n.return = t, t = n;
      else {
        if (t === e) break;
        for (; t.sibling === null; ) {
          if (t.return === null || t.return === e) return !0;
          t = t.return;
        }
        t.sibling.return = t.return, t = t.sibling;
      }
    }
    return !0;
  }
  function $n(e, t) {
    for (t &= ~no, t &= ~hi, e.suspendedLanes |= t, e.pingedLanes &= ~t, e = e.expirationTimes; 0 < t; ) {
      var n = 31 - Ut(t), r = 1 << n;
      e[n] = -1, t &= ~r;
    }
  }
  function $a(e) {
    if ((je & 6) !== 0) throw Error(a(327));
    Rr();
    var t = zl(e, 0);
    if ((t & 1) === 0) return St(e, Ve()), null;
    var n = xi(e, t);
    if (e.tag !== 0 && n === 2) {
      var r = $i(e);
      r !== 0 && (t = r, n = so(e, r));
    }
    if (n === 1) throw n = hl, er(e, 0), $n(e, t), St(e, Ve()), n;
    if (n === 6) throw Error(a(345));
    return e.finishedWork = e.current.alternate, e.finishedLanes = t, tr(e, kt, wn), St(e, Ve()), null;
  }
  function uo(e, t) {
    var n = je;
    je |= 1;
    try {
      return e(t);
    } finally {
      je = n, je === 0 && (zr = Ve() + 500, Kl && Tn());
    }
  }
  function bn(e) {
    In !== null && In.tag === 0 && (je & 6) === 0 && Rr();
    var t = je;
    je |= 1;
    var n = At.transition, r = Pe;
    try {
      if (At.transition = null, Pe = 1, e) return e();
    } finally {
      Pe = r, At.transition = n, je = t, (je & 6) === 0 && Tn();
    }
  }
  function ao() {
    Rt = Cr.current, $e(Cr);
  }
  function er(e, t) {
    e.finishedWork = null, e.finishedLanes = 0;
    var n = e.timeoutHandle;
    if (n !== -1 && (e.timeoutHandle = -1, Pd(n)), Ke !== null) for (n = Ke.return; n !== null; ) {
      var r = n;
      switch (gs(r), r.tag) {
        case 1:
          r = r.type.childContextTypes, r != null && Vl();
          break;
        case 3:
          Er(), $e(gt), $e(st), Ps();
          break;
        case 5:
          Rs(r);
          break;
        case 4:
          Er();
          break;
        case 13:
          $e(Be);
          break;
        case 19:
          $e(Be);
          break;
        case 10:
          Es(r.type._context);
          break;
        case 22:
        case 23:
          ao();
      }
      n = n.return;
    }
    if (be = e, Ke = e = qn(e.current, null), it = Rt = t, Xe = 0, hl = null, no = hi = Jn = 0, kt = ml = null, Yn !== null) {
      for (t = 0; t < Yn.length; t++) if (n = Yn[t], r = n.interleaved, r !== null) {
        n.interleaved = null;
        var l = r.next, i = n.pending;
        if (i !== null) {
          var s = i.next;
          i.next = l, r.next = s;
        }
        n.pending = r;
      }
      Yn = null;
    }
    return e;
  }
  function qa(e, t) {
    do {
      var n = Ke;
      try {
        if (js(), ri.current = oi, li) {
          for (var r = We.memoizedState; r !== null; ) {
            var l = r.queue;
            l !== null && (l.pending = null), r = r.next;
          }
          li = !1;
        }
        if (Zn = 0, Je = Ye = We = null, ul = !1, al = 0, to.current = null, n === null || n.return === null) {
          Xe = 1, hl = t, Ke = null;
          break;
        }
        e: {
          var i = e, s = n.return, d = n, f = t;
          if (t = it, d.flags |= 32768, f !== null && typeof f == "object" && typeof f.then == "function") {
            var w = f, _ = d, z = _.tag;
            if ((_.mode & 1) === 0 && (z === 0 || z === 11 || z === 15)) {
              var N = _.alternate;
              N ? (_.updateQueue = N.updateQueue, _.memoizedState = N.memoizedState, _.lanes = N.lanes) : (_.updateQueue = null, _.memoizedState = null);
            }
            var $ = da(s);
            if ($ !== null) {
              $.flags &= -257, fa($, s, d, i, t), $.mode & 1 && ca(i, w, t), t = $, f = w;
              var U = t.updateQueue;
              if (U === null) {
                var W = /* @__PURE__ */ new Set();
                W.add(f), t.updateQueue = W;
              } else U.add(f);
              break e;
            } else {
              if ((t & 1) === 0) {
                ca(i, w, t), co();
                break e;
              }
              f = Error(a(426));
            }
          } else if (Ue && d.mode & 1) {
            var Qe = da(s);
            if (Qe !== null) {
              (Qe.flags & 65536) === 0 && (Qe.flags |= 256), fa(Qe, s, d, i, t), ks(Nr(f, d));
              break e;
            }
          }
          i = f = Nr(f, d), Xe !== 4 && (Xe = 2), ml === null ? ml = [i] : ml.push(i), i = s;
          do {
            switch (i.tag) {
              case 3:
                i.flags |= 65536, t &= -t, i.lanes |= t;
                var v = ua(i, f, t);
                Ou(i, v);
                break e;
              case 1:
                d = f;
                var h = i.type, g = i.stateNode;
                if ((i.flags & 128) === 0 && (typeof h.getDerivedStateFromError == "function" || g !== null && typeof g.componentDidCatch == "function" && (Fn === null || !Fn.has(g)))) {
                  i.flags |= 65536, t &= -t, i.lanes |= t;
                  var R = aa(i, d, t);
                  Ou(i, R);
                  break e;
                }
            }
            i = i.return;
          } while (i !== null);
        }
        Wa(n);
      } catch (Q) {
        t = Q, Ke === n && n !== null && (Ke = n = n.return);
        continue;
      }
      break;
    } while (!0);
  }
  function Ua() {
    var e = pi.current;
    return pi.current = oi, e === null ? oi : e;
  }
  function co() {
    (Xe === 0 || Xe === 3 || Xe === 2) && (Xe = 4), be === null || (Jn & 268435455) === 0 && (hi & 268435455) === 0 || $n(be, it);
  }
  function xi(e, t) {
    var n = je;
    je |= 2;
    var r = Ua();
    (be !== e || it !== t) && (wn = null, er(e, t));
    do
      try {
        nf();
        break;
      } catch (l) {
        qa(e, l);
      }
    while (!0);
    if (js(), je = n, pi.current = r, Ke !== null) throw Error(a(261));
    return be = null, it = 0, Xe;
  }
  function nf() {
    for (; Ke !== null; ) Ba(Ke);
  }
  function rf() {
    for (; Ke !== null && !yt(); ) Ba(Ke);
  }
  function Ba(e) {
    var t = Qa(e.alternate, e, Rt);
    e.memoizedProps = e.pendingProps, t === null ? Wa(e) : Ke = t, to.current = null;
  }
  function Wa(e) {
    var t = e;
    do {
      var n = t.alternate;
      if (e = t.return, (t.flags & 32768) === 0) {
        if (n = Yd(n, t, Rt), n !== null) {
          Ke = n;
          return;
        }
      } else {
        if (n = Xd(n, t), n !== null) {
          n.flags &= 32767, Ke = n;
          return;
        }
        if (e !== null) e.flags |= 32768, e.subtreeFlags = 0, e.deletions = null;
        else {
          Xe = 6, Ke = null;
          return;
        }
      }
      if (t = t.sibling, t !== null) {
        Ke = t;
        return;
      }
      Ke = t = e;
    } while (t !== null);
    Xe === 0 && (Xe = 5);
  }
  function tr(e, t, n) {
    var r = Pe, l = At.transition;
    try {
      At.transition = null, Pe = 1, lf(e, t, n, r);
    } finally {
      At.transition = l, Pe = r;
    }
    return null;
  }
  function lf(e, t, n, r) {
    do
      Rr();
    while (In !== null);
    if ((je & 6) !== 0) throw Error(a(327));
    n = e.finishedWork;
    var l = e.finishedLanes;
    if (n === null) return null;
    if (e.finishedWork = null, e.finishedLanes = 0, n === e.current) throw Error(a(177));
    e.callbackNode = null, e.callbackPriority = 0;
    var i = n.lanes | n.childLanes;
    if (Dc(e, i), e === be && (Ke = be = null, it = 0), (n.subtreeFlags & 2064) === 0 && (n.flags & 2064) === 0 || vi || (vi = !0, Ka(El, function() {
      return Rr(), null;
    })), i = (n.flags & 15990) !== 0, (n.subtreeFlags & 15990) !== 0 || i) {
      i = At.transition, At.transition = null;
      var s = Pe;
      Pe = 1;
      var d = je;
      je |= 4, to.current = null, Jd(e, n), Ma(n, e), Ed(cs), Pl = !!as, cs = as = null, e.current = n, bd(n), dn(), je = d, Pe = s, At.transition = i;
    } else e.current = n;
    if (vi && (vi = !1, In = e, yi = l), i = e.pendingLanes, i === 0 && (Fn = null), Tc(n.stateNode), St(e, Ve()), t !== null) for (r = e.onRecoverableError, n = 0; n < t.length; n++) l = t[n], r(l.value, { componentStack: l.stack, digest: l.digest });
    if (mi) throw mi = !1, e = lo, lo = null, e;
    return (yi & 1) !== 0 && e.tag !== 0 && Rr(), i = e.pendingLanes, (i & 1) !== 0 ? e === io ? vl++ : (vl = 0, io = e) : vl = 0, Tn(), null;
  }
  function Rr() {
    if (In !== null) {
      var e = Po(yi), t = At.transition, n = Pe;
      try {
        if (At.transition = null, Pe = 16 > e ? 16 : e, In === null) var r = !1;
        else {
          if (e = In, In = null, yi = 0, (je & 6) !== 0) throw Error(a(331));
          var l = je;
          for (je |= 4, q = e.current; q !== null; ) {
            var i = q, s = i.child;
            if ((q.flags & 16) !== 0) {
              var d = i.deletions;
              if (d !== null) {
                for (var f = 0; f < d.length; f++) {
                  var w = d[f];
                  for (q = w; q !== null; ) {
                    var _ = q;
                    switch (_.tag) {
                      case 0:
                      case 11:
                      case 15:
                        pl(8, _, i);
                    }
                    var z = _.child;
                    if (z !== null) z.return = _, q = z;
                    else for (; q !== null; ) {
                      _ = q;
                      var N = _.sibling, $ = _.return;
                      if (za(_), _ === w) {
                        q = null;
                        break;
                      }
                      if (N !== null) {
                        N.return = $, q = N;
                        break;
                      }
                      q = $;
                    }
                  }
                }
                var U = i.alternate;
                if (U !== null) {
                  var W = U.child;
                  if (W !== null) {
                    U.child = null;
                    do {
                      var Qe = W.sibling;
                      W.sibling = null, W = Qe;
                    } while (W !== null);
                  }
                }
                q = i;
              }
            }
            if ((i.subtreeFlags & 2064) !== 0 && s !== null) s.return = i, q = s;
            else e: for (; q !== null; ) {
              if (i = q, (i.flags & 2048) !== 0) switch (i.tag) {
                case 0:
                case 11:
                case 15:
                  pl(9, i, i.return);
              }
              var v = i.sibling;
              if (v !== null) {
                v.return = i.return, q = v;
                break e;
              }
              q = i.return;
            }
          }
          var h = e.current;
          for (q = h; q !== null; ) {
            s = q;
            var g = s.child;
            if ((s.subtreeFlags & 2064) !== 0 && g !== null) g.return = s, q = g;
            else e: for (s = h; q !== null; ) {
              if (d = q, (d.flags & 2048) !== 0) try {
                switch (d.tag) {
                  case 0:
                  case 11:
                  case 15:
                    fi(9, d);
                }
              } catch (Q) {
                He(d, d.return, Q);
              }
              if (d === s) {
                q = null;
                break e;
              }
              var R = d.sibling;
              if (R !== null) {
                R.return = d.return, q = R;
                break e;
              }
              q = d.return;
            }
          }
          if (je = l, Tn(), Jt && typeof Jt.onPostCommitFiberRoot == "function") try {
            Jt.onPostCommitFiberRoot(Nl, e);
          } catch {
          }
          r = !0;
        }
        return r;
      } finally {
        Pe = n, At.transition = t;
      }
    }
    return !1;
  }
  function Ha(e, t, n) {
    t = Nr(n, t), t = ua(e, t, 1), e = An(e, t, 1), t = ft(), e !== null && (qr(e, 1, t), St(e, t));
  }
  function He(e, t, n) {
    if (e.tag === 3) Ha(e, e, n);
    else for (; t !== null; ) {
      if (t.tag === 3) {
        Ha(t, e, n);
        break;
      } else if (t.tag === 1) {
        var r = t.stateNode;
        if (typeof t.type.getDerivedStateFromError == "function" || typeof r.componentDidCatch == "function" && (Fn === null || !Fn.has(r))) {
          e = Nr(n, e), e = aa(t, e, 1), t = An(t, e, 1), e = ft(), t !== null && (qr(t, 1, e), St(t, e));
          break;
        }
      }
      t = t.return;
    }
  }
  function sf(e, t, n) {
    var r = e.pingCache;
    r !== null && r.delete(t), t = ft(), e.pingedLanes |= e.suspendedLanes & n, be === e && (it & n) === n && (Xe === 4 || Xe === 3 && (it & 130023424) === it && 500 > Ve() - ro ? er(e, 0) : no |= n), St(e, t);
  }
  function Va(e, t) {
    t === 0 && ((e.mode & 1) === 0 ? t = 1 : (t = Cl, Cl <<= 1, (Cl & 130023424) === 0 && (Cl = 4194304)));
    var n = ft();
    e = vn(e, t), e !== null && (qr(e, t, n), St(e, n));
  }
  function of(e) {
    var t = e.memoizedState, n = 0;
    t !== null && (n = t.retryLane), Va(e, n);
  }
  function uf(e, t) {
    var n = 0;
    switch (e.tag) {
      case 13:
        var r = e.stateNode, l = e.memoizedState;
        l !== null && (n = l.retryLane);
        break;
      case 19:
        r = e.stateNode;
        break;
      default:
        throw Error(a(314));
    }
    r !== null && r.delete(t), Va(e, n);
  }
  var Qa;
  Qa = function(e, t, n) {
    if (e !== null) if (e.memoizedProps !== t.pendingProps || gt.current) xt = !0;
    else {
      if ((e.lanes & n) === 0 && (t.flags & 128) === 0) return xt = !1, Gd(e, t, n);
      xt = (e.flags & 131072) !== 0;
    }
    else xt = !1, Ue && (t.flags & 1048576) !== 0 && Nu(t, Yl, t.index);
    switch (t.lanes = 0, t.tag) {
      case 2:
        var r = t.type;
        ci(e, t), e = t.pendingProps;
        var l = yr(t, st.current);
        jr(t, n), l = As(null, t, r, e, l, n);
        var i = Os();
        return t.flags |= 1, typeof l == "object" && l !== null && typeof l.render == "function" && l.$$typeof === void 0 ? (t.tag = 1, t.memoizedState = null, t.updateQueue = null, wt(r) ? (i = !0, Ql(t)) : i = !1, t.memoizedState = l.state !== null && l.state !== void 0 ? l.state : null, Cs(t), l.updater = ui, t.stateNode = l, l._reactInternals = t, Us(t, r, e, n), t = Vs(null, t, r, !0, i, n)) : (t.tag = 0, Ue && i && ys(t), dt(null, t, l, n), t = t.child), t;
      case 16:
        r = t.elementType;
        e: {
          switch (ci(e, t), e = t.pendingProps, l = r._init, r = l(r._payload), t.type = r, l = t.tag = cf(r), e = Ht(r, e), l) {
            case 0:
              t = Hs(null, t, r, e, n);
              break e;
            case 1:
              t = ga(null, t, r, e, n);
              break e;
            case 11:
              t = pa(null, t, r, e, n);
              break e;
            case 14:
              t = ha(null, t, r, Ht(r.type, e), n);
              break e;
          }
          throw Error(a(
            306,
            r,
            ""
          ));
        }
        return t;
      case 0:
        return r = t.type, l = t.pendingProps, l = t.elementType === r ? l : Ht(r, l), Hs(e, t, r, l, n);
      case 1:
        return r = t.type, l = t.pendingProps, l = t.elementType === r ? l : Ht(r, l), ga(e, t, r, l, n);
      case 3:
        e: {
          if (wa(t), e === null) throw Error(a(387));
          r = t.pendingProps, i = t.memoizedState, l = i.element, Au(e, t), ti(t, r, null, n);
          var s = t.memoizedState;
          if (r = s.element, i.isDehydrated) if (i = { element: r, isDehydrated: !1, cache: s.cache, pendingSuspenseBoundaries: s.pendingSuspenseBoundaries, transitions: s.transitions }, t.updateQueue.baseState = i, t.memoizedState = i, t.flags & 256) {
            l = Nr(Error(a(423)), t), t = xa(e, t, r, n, l);
            break e;
          } else if (r !== l) {
            l = Nr(Error(a(424)), t), t = xa(e, t, r, n, l);
            break e;
          } else for (zt = Rn(t.stateNode.containerInfo.firstChild), Ct = t, Ue = !0, Wt = null, n = Tu(t, null, r, n), t.child = n; n; ) n.flags = n.flags & -3 | 4096, n = n.sibling;
          else {
            if (xr(), r === l) {
              t = gn(e, t, n);
              break e;
            }
            dt(e, t, r, n);
          }
          t = t.child;
        }
        return t;
      case 5:
        return Iu(t), e === null && xs(t), r = t.type, l = t.pendingProps, i = e !== null ? e.memoizedProps : null, s = l.children, ds(r, l) ? s = null : i !== null && ds(r, i) && (t.flags |= 32), ya(e, t), dt(e, t, s, n), t.child;
      case 6:
        return e === null && xs(t), null;
      case 13:
        return ka(e, t, n);
      case 4:
        return zs(t, t.stateNode.containerInfo), r = t.pendingProps, e === null ? t.child = kr(t, null, r, n) : dt(e, t, r, n), t.child;
      case 11:
        return r = t.type, l = t.pendingProps, l = t.elementType === r ? l : Ht(r, l), pa(e, t, r, l, n);
      case 7:
        return dt(e, t, t.pendingProps, n), t.child;
      case 8:
        return dt(e, t, t.pendingProps.children, n), t.child;
      case 12:
        return dt(e, t, t.pendingProps.children, n), t.child;
      case 10:
        e: {
          if (r = t.type._context, l = t.pendingProps, i = t.memoizedProps, s = l.value, Ie(Jl, r._currentValue), r._currentValue = s, i !== null) if (Bt(i.value, s)) {
            if (i.children === l.children && !gt.current) {
              t = gn(e, t, n);
              break e;
            }
          } else for (i = t.child, i !== null && (i.return = t); i !== null; ) {
            var d = i.dependencies;
            if (d !== null) {
              s = i.child;
              for (var f = d.firstContext; f !== null; ) {
                if (f.context === r) {
                  if (i.tag === 1) {
                    f = yn(-1, n & -n), f.tag = 2;
                    var w = i.updateQueue;
                    if (w !== null) {
                      w = w.shared;
                      var _ = w.pending;
                      _ === null ? f.next = f : (f.next = _.next, _.next = f), w.pending = f;
                    }
                  }
                  i.lanes |= n, f = i.alternate, f !== null && (f.lanes |= n), Ns(
                    i.return,
                    n,
                    t
                  ), d.lanes |= n;
                  break;
                }
                f = f.next;
              }
            } else if (i.tag === 10) s = i.type === t.type ? null : i.child;
            else if (i.tag === 18) {
              if (s = i.return, s === null) throw Error(a(341));
              s.lanes |= n, d = s.alternate, d !== null && (d.lanes |= n), Ns(s, n, t), s = i.sibling;
            } else s = i.child;
            if (s !== null) s.return = i;
            else for (s = i; s !== null; ) {
              if (s === t) {
                s = null;
                break;
              }
              if (i = s.sibling, i !== null) {
                i.return = s.return, s = i;
                break;
              }
              s = s.return;
            }
            i = s;
          }
          dt(e, t, l.children, n), t = t.child;
        }
        return t;
      case 9:
        return l = t.type, r = t.pendingProps.children, jr(t, n), l = Tt(l), r = r(l), t.flags |= 1, dt(e, t, r, n), t.child;
      case 14:
        return r = t.type, l = Ht(r, t.pendingProps), l = Ht(r.type, l), ha(e, t, r, l, n);
      case 15:
        return ma(e, t, t.type, t.pendingProps, n);
      case 17:
        return r = t.type, l = t.pendingProps, l = t.elementType === r ? l : Ht(r, l), ci(e, t), t.tag = 1, wt(r) ? (e = !0, Ql(t)) : e = !1, jr(t, n), sa(t, r, l), Us(t, r, l, n), Vs(null, t, r, !0, e, n);
      case 19:
        return ja(e, t, n);
      case 22:
        return va(e, t, n);
    }
    throw Error(a(156, t.tag));
  };
  function Ka(e, t) {
    return Dr(e, t);
  }
  function af(e, t, n, r) {
    this.tag = e, this.key = n, this.sibling = this.child = this.return = this.stateNode = this.type = this.elementType = null, this.index = 0, this.ref = null, this.pendingProps = t, this.dependencies = this.memoizedState = this.updateQueue = this.memoizedProps = null, this.mode = r, this.subtreeFlags = this.flags = 0, this.deletions = null, this.childLanes = this.lanes = 0, this.alternate = null;
  }
  function Ot(e, t, n, r) {
    return new af(e, t, n, r);
  }
  function fo(e) {
    return e = e.prototype, !(!e || !e.isReactComponent);
  }
  function cf(e) {
    if (typeof e == "function") return fo(e) ? 1 : 0;
    if (e != null) {
      if (e = e.$$typeof, e === ze) return 11;
      if (e === Te) return 14;
    }
    return 2;
  }
  function qn(e, t) {
    var n = e.alternate;
    return n === null ? (n = Ot(e.tag, t, e.key, e.mode), n.elementType = e.elementType, n.type = e.type, n.stateNode = e.stateNode, n.alternate = e, e.alternate = n) : (n.pendingProps = t, n.type = e.type, n.flags = 0, n.subtreeFlags = 0, n.deletions = null), n.flags = e.flags & 14680064, n.childLanes = e.childLanes, n.lanes = e.lanes, n.child = e.child, n.memoizedProps = e.memoizedProps, n.memoizedState = e.memoizedState, n.updateQueue = e.updateQueue, t = e.dependencies, n.dependencies = t === null ? null : { lanes: t.lanes, firstContext: t.firstContext }, n.sibling = e.sibling, n.index = e.index, n.ref = e.ref, n;
  }
  function ki(e, t, n, r, l, i) {
    var s = 2;
    if (r = e, typeof e == "function") fo(e) && (s = 1);
    else if (typeof e == "string") s = 5;
    else e: switch (e) {
      case D:
        return nr(n.children, l, i, t);
      case C:
        s = 8, l |= 8;
        break;
      case ce:
        return e = Ot(12, n, t, l | 2), e.elementType = ce, e.lanes = i, e;
      case Ee:
        return e = Ot(13, n, t, l), e.elementType = Ee, e.lanes = i, e;
      case ke:
        return e = Ot(19, n, t, l), e.elementType = ke, e.lanes = i, e;
      case ue:
        return Si(n, l, i, t);
      default:
        if (typeof e == "object" && e !== null) switch (e.$$typeof) {
          case Z:
            s = 10;
            break e;
          case pe:
            s = 9;
            break e;
          case ze:
            s = 11;
            break e;
          case Te:
            s = 14;
            break e;
          case Re:
            s = 16, r = null;
            break e;
        }
        throw Error(a(130, e == null ? e : typeof e, ""));
    }
    return t = Ot(s, n, t, l), t.elementType = e, t.type = r, t.lanes = i, t;
  }
  function nr(e, t, n, r) {
    return e = Ot(7, e, r, t), e.lanes = n, e;
  }
  function Si(e, t, n, r) {
    return e = Ot(22, e, r, t), e.elementType = ue, e.lanes = n, e.stateNode = { isHidden: !1 }, e;
  }
  function po(e, t, n) {
    return e = Ot(6, e, null, t), e.lanes = n, e;
  }
  function ho(e, t, n) {
    return t = Ot(4, e.children !== null ? e.children : [], e.key, t), t.lanes = n, t.stateNode = { containerInfo: e.containerInfo, pendingChildren: null, implementation: e.implementation }, t;
  }
  function df(e, t, n, r, l) {
    this.tag = t, this.containerInfo = e, this.finishedWork = this.pingCache = this.current = this.pendingChildren = null, this.timeoutHandle = -1, this.callbackNode = this.pendingContext = this.context = null, this.callbackPriority = 0, this.eventTimes = qi(0), this.expirationTimes = qi(-1), this.entangledLanes = this.finishedLanes = this.mutableReadLanes = this.expiredLanes = this.pingedLanes = this.suspendedLanes = this.pendingLanes = 0, this.entanglements = qi(0), this.identifierPrefix = r, this.onRecoverableError = l, this.mutableSourceEagerHydrationData = null;
  }
  function mo(e, t, n, r, l, i, s, d, f) {
    return e = new df(e, t, n, d, f), t === 1 ? (t = 1, i === !0 && (t |= 8)) : t = 0, i = Ot(3, null, null, t), e.current = i, i.stateNode = e, i.memoizedState = { element: r, isDehydrated: n, cache: null, transitions: null, pendingSuspenseBoundaries: null }, Cs(i), e;
  }
  function ff(e, t, n) {
    var r = 3 < arguments.length && arguments[3] !== void 0 ? arguments[3] : null;
    return { $$typeof: ge, key: r == null ? null : "" + r, children: e, containerInfo: t, implementation: n };
  }
  function Ga(e) {
    if (!e) return Pn;
    e = e._reactInternals;
    e: {
      if (vt(e) !== e || e.tag !== 1) throw Error(a(170));
      var t = e;
      do {
        switch (t.tag) {
          case 3:
            t = t.stateNode.context;
            break e;
          case 1:
            if (wt(t.type)) {
              t = t.stateNode.__reactInternalMemoizedMergedChildContext;
              break e;
            }
        }
        t = t.return;
      } while (t !== null);
      throw Error(a(171));
    }
    if (e.tag === 1) {
      var n = e.type;
      if (wt(n)) return Su(e, n, t);
    }
    return t;
  }
  function Ya(e, t, n, r, l, i, s, d, f) {
    return e = mo(n, r, !0, e, l, i, s, d, f), e.context = Ga(null), n = e.current, r = ft(), l = Dn(n), i = yn(r, l), i.callback = t ?? null, An(n, i, l), e.current.lanes = l, qr(e, l, r), St(e, r), e;
  }
  function ji(e, t, n, r) {
    var l = t.current, i = ft(), s = Dn(l);
    return n = Ga(n), t.context === null ? t.context = n : t.pendingContext = n, t = yn(i, s), t.payload = { element: e }, r = r === void 0 ? null : r, r !== null && (t.callback = r), e = An(l, t, s), e !== null && (Kt(e, l, s, i), ei(e, l, s)), s;
  }
  function Ei(e) {
    if (e = e.current, !e.child) return null;
    switch (e.child.tag) {
      case 5:
        return e.child.stateNode;
      default:
        return e.child.stateNode;
    }
  }
  function Xa(e, t) {
    if (e = e.memoizedState, e !== null && e.dehydrated !== null) {
      var n = e.retryLane;
      e.retryLane = n !== 0 && n < t ? n : t;
    }
  }
  function vo(e, t) {
    Xa(e, t), (e = e.alternate) && Xa(e, t);
  }
  function pf() {
    return null;
  }
  var Za = typeof reportError == "function" ? reportError : function(e) {
    console.error(e);
  };
  function yo(e) {
    this._internalRoot = e;
  }
  Ni.prototype.render = yo.prototype.render = function(e) {
    var t = this._internalRoot;
    if (t === null) throw Error(a(409));
    ji(e, t, null, null);
  }, Ni.prototype.unmount = yo.prototype.unmount = function() {
    var e = this._internalRoot;
    if (e !== null) {
      this._internalRoot = null;
      var t = e.containerInfo;
      bn(function() {
        ji(null, e, null, null);
      }), t[fn] = null;
    }
  };
  function Ni(e) {
    this._internalRoot = e;
  }
  Ni.prototype.unstable_scheduleHydration = function(e) {
    if (e) {
      var t = Ao();
      e = { blockedOn: null, target: e, priority: t };
      for (var n = 0; n < _n.length && t !== 0 && t < _n[n].priority; n++) ;
      _n.splice(n, 0, e), n === 0 && Io(e);
    }
  };
  function go(e) {
    return !(!e || e.nodeType !== 1 && e.nodeType !== 9 && e.nodeType !== 11);
  }
  function _i(e) {
    return !(!e || e.nodeType !== 1 && e.nodeType !== 9 && e.nodeType !== 11 && (e.nodeType !== 8 || e.nodeValue !== " react-mount-point-unstable "));
  }
  function Ja() {
  }
  function hf(e, t, n, r, l) {
    if (l) {
      if (typeof r == "function") {
        var i = r;
        r = function() {
          var w = Ei(s);
          i.call(w);
        };
      }
      var s = Ya(t, r, e, 0, null, !1, !1, "", Ja);
      return e._reactRootContainer = s, e[fn] = s.current, el(e.nodeType === 8 ? e.parentNode : e), bn(), s;
    }
    for (; l = e.lastChild; ) e.removeChild(l);
    if (typeof r == "function") {
      var d = r;
      r = function() {
        var w = Ei(f);
        d.call(w);
      };
    }
    var f = mo(e, 0, !1, null, null, !1, !1, "", Ja);
    return e._reactRootContainer = f, e[fn] = f.current, el(e.nodeType === 8 ? e.parentNode : e), bn(function() {
      ji(t, f, n, r);
    }), f;
  }
  function Ci(e, t, n, r, l) {
    var i = n._reactRootContainer;
    if (i) {
      var s = i;
      if (typeof l == "function") {
        var d = l;
        l = function() {
          var f = Ei(s);
          d.call(f);
        };
      }
      ji(t, s, e, l);
    } else s = hf(n, t, e, l, r);
    return Ei(s);
  }
  To = function(e) {
    switch (e.tag) {
      case 3:
        var t = e.stateNode;
        if (t.current.memoizedState.isDehydrated) {
          var n = $r(t.pendingLanes);
          n !== 0 && (Ui(t, n | 1), St(t, Ve()), (je & 6) === 0 && (zr = Ve() + 500, Tn()));
        }
        break;
      case 13:
        bn(function() {
          var r = vn(e, 1);
          if (r !== null) {
            var l = ft();
            Kt(r, e, 1, l);
          }
        }), vo(e, 1);
    }
  }, Bi = function(e) {
    if (e.tag === 13) {
      var t = vn(e, 134217728);
      if (t !== null) {
        var n = ft();
        Kt(t, e, 134217728, n);
      }
      vo(e, 134217728);
    }
  }, Mo = function(e) {
    if (e.tag === 13) {
      var t = Dn(e), n = vn(e, t);
      if (n !== null) {
        var r = ft();
        Kt(n, e, t, r);
      }
      vo(e, t);
    }
  }, Ao = function() {
    return Pe;
  }, Oo = function(e, t) {
    var n = Pe;
    try {
      return Pe = e, t();
    } finally {
      Pe = n;
    }
  }, Hn = function(e, t, n) {
    switch (t) {
      case "input":
        if (Oe(e, n), t = n.name, n.type === "radio" && t != null) {
          for (n = e; n.parentNode; ) n = n.parentNode;
          for (n = n.querySelectorAll("input[name=" + JSON.stringify("" + t) + '][type="radio"]'), t = 0; t < n.length; t++) {
            var r = n[t];
            if (r !== e && r.form === e.form) {
              var l = Hl(r);
              if (!l) throw Error(a(90));
              ye(r), Oe(r, l);
            }
          }
        }
        break;
      case "textarea":
        Dt(e, n);
        break;
      case "select":
        t = n.value, t != null && pt(e, !!n.multiple, t, !1);
    }
  }, Sl = uo, O = bn;
  var mf = { usingClientEntryPoint: !1, Events: [rl, mr, Hl, Or, kl, uo] }, yl = { findFiberByHostInstance: Vn, bundleType: 0, version: "18.3.1", rendererPackageName: "react-dom" }, vf = { bundleType: yl.bundleType, version: yl.version, rendererPackageName: yl.rendererPackageName, rendererConfig: yl.rendererConfig, overrideHookState: null, overrideHookStateDeletePath: null, overrideHookStateRenamePath: null, overrideProps: null, overridePropsDeletePath: null, overridePropsRenamePath: null, setErrorHandler: null, setSuspenseHandler: null, scheduleUpdate: null, currentDispatcherRef: ee.ReactCurrentDispatcher, findHostInstanceByFiber: function(e) {
    return e = Fr(e), e === null ? null : e.stateNode;
  }, findFiberByHostInstance: yl.findFiberByHostInstance || pf, findHostInstancesForRefresh: null, scheduleRefresh: null, scheduleRoot: null, setRefreshHandler: null, getCurrentFiber: null, reconcilerVersion: "18.3.1-next-f1338f8080-20240426" };
  if (typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ < "u") {
    var zi = __REACT_DEVTOOLS_GLOBAL_HOOK__;
    if (!zi.isDisabled && zi.supportsFiber) try {
      Nl = zi.inject(vf), Jt = zi;
    } catch {
    }
  }
  return jt.__SECRET_INTERNALS_DO_NOT_USE_OR_YOU_WILL_BE_FIRED = mf, jt.createPortal = function(e, t) {
    var n = 2 < arguments.length && arguments[2] !== void 0 ? arguments[2] : null;
    if (!go(t)) throw Error(a(200));
    return ff(e, t, null, n);
  }, jt.createRoot = function(e, t) {
    if (!go(e)) throw Error(a(299));
    var n = !1, r = "", l = Za;
    return t != null && (t.unstable_strictMode === !0 && (n = !0), t.identifierPrefix !== void 0 && (r = t.identifierPrefix), t.onRecoverableError !== void 0 && (l = t.onRecoverableError)), t = mo(e, 1, !1, null, null, n, !1, r, l), e[fn] = t.current, el(e.nodeType === 8 ? e.parentNode : e), new yo(t);
  }, jt.findDOMNode = function(e) {
    if (e == null) return null;
    if (e.nodeType === 1) return e;
    var t = e._reactInternals;
    if (t === void 0)
      throw typeof e.render == "function" ? Error(a(188)) : (e = Object.keys(e).join(","), Error(a(268, e)));
    return e = Fr(t), e = e === null ? null : e.stateNode, e;
  }, jt.flushSync = function(e) {
    return bn(e);
  }, jt.hydrate = function(e, t, n) {
    if (!_i(t)) throw Error(a(200));
    return Ci(null, e, t, !0, n);
  }, jt.hydrateRoot = function(e, t, n) {
    if (!go(e)) throw Error(a(405));
    var r = n != null && n.hydratedSources || null, l = !1, i = "", s = Za;
    if (n != null && (n.unstable_strictMode === !0 && (l = !0), n.identifierPrefix !== void 0 && (i = n.identifierPrefix), n.onRecoverableError !== void 0 && (s = n.onRecoverableError)), t = Ya(t, null, e, 1, n ?? null, l, !1, i, s), e[fn] = t.current, el(e), r) for (e = 0; e < r.length; e++) n = r[e], l = n._getVersion, l = l(n._source), t.mutableSourceEagerHydrationData == null ? t.mutableSourceEagerHydrationData = [n, l] : t.mutableSourceEagerHydrationData.push(
      n,
      l
    );
    return new Ni(t);
  }, jt.render = function(e, t, n) {
    if (!_i(t)) throw Error(a(200));
    return Ci(null, e, t, !1, n);
  }, jt.unmountComponentAtNode = function(e) {
    if (!_i(e)) throw Error(a(40));
    return e._reactRootContainer ? (bn(function() {
      Ci(null, null, e, !1, function() {
        e._reactRootContainer = null, e[fn] = null;
      });
    }), !0) : !1;
  }, jt.unstable_batchedUpdates = uo, jt.unstable_renderSubtreeIntoContainer = function(e, t, n, r) {
    if (!_i(n)) throw Error(a(200));
    if (e == null || e._reactInternals === void 0) throw Error(a(38));
    return Ci(e, t, n, !1, r);
  }, jt.version = "18.3.1-next-f1338f8080-20240426", jt;
}
var sc;
function yc() {
  if (sc) return ko.exports;
  sc = 1;
  function u() {
    if (!(typeof __REACT_DEVTOOLS_GLOBAL_HOOK__ > "u" || typeof __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE != "function"))
      try {
        __REACT_DEVTOOLS_GLOBAL_HOOK__.checkDCE(u);
      } catch (m) {
        console.error(m);
      }
  }
  return u(), ko.exports = jf(), ko.exports;
}
var oc;
function Ef() {
  if (oc) return Ri;
  oc = 1;
  var u = yc();
  return Ri.createRoot = u.createRoot, Ri.hydrateRoot = u.hydrateRoot, Ri;
}
var Nf = Ef();
/**
 * @license lucide-react v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */
const _f = (u) => u.replace(/([a-z0-9])([A-Z])/g, "$1-$2").toLowerCase(), gc = (...u) => u.filter((m, a, x) => !!m && m.trim() !== "" && x.indexOf(m) === a).join(" ").trim();
/**
 * @license lucide-react v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */
var Cf = {
  xmlns: "http://www.w3.org/2000/svg",
  width: 24,
  height: 24,
  viewBox: "0 0 24 24",
  fill: "none",
  stroke: "currentColor",
  strokeWidth: 2,
  strokeLinecap: "round",
  strokeLinejoin: "round"
};
/**
 * @license lucide-react v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */
const zf = L.forwardRef(
  ({
    color: u = "currentColor",
    size: m = 24,
    strokeWidth: a = 2,
    absoluteStrokeWidth: x,
    className: S = "",
    children: j,
    iconNode: F,
    ...G
  }, A) => L.createElement(
    "svg",
    {
      ref: A,
      ...Cf,
      width: m,
      height: m,
      stroke: u,
      strokeWidth: x ? Number(a) * 24 / Number(m) : a,
      className: gc("lucide", S),
      ...G
    },
    [
      ...F.map(([Y, T]) => L.createElement(Y, T)),
      ...Array.isArray(j) ? j : [j]
    ]
  )
);
/**
 * @license lucide-react v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */
const Ft = (u, m) => {
  const a = L.forwardRef(
    ({ className: x, ...S }, j) => L.createElement(zf, {
      ref: j,
      iconNode: m,
      className: gc(`lucide-${_f(u)}`, x),
      ...S
    })
  );
  return a.displayName = `${u}`, a;
};
/**
 * @license lucide-react v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */
const Rf = Ft("Activity", [
  [
    "path",
    {
      d: "M22 12h-2.48a2 2 0 0 0-1.93 1.46l-2.35 8.36a.25.25 0 0 1-.48 0L9.24 2.18a.25.25 0 0 0-.48 0l-2.35 8.36A2 2 0 0 1 4.49 12H2",
      key: "169zse"
    }
  ]
]);
/**
 * @license lucide-react v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */
const Lf = Ft("Brain", [
  [
    "path",
    {
      d: "M12 5a3 3 0 1 0-5.997.125 4 4 0 0 0-2.526 5.77 4 4 0 0 0 .556 6.588A4 4 0 1 0 12 18Z",
      key: "l5xja"
    }
  ],
  [
    "path",
    {
      d: "M12 5a3 3 0 1 1 5.997.125 4 4 0 0 1 2.526 5.77 4 4 0 0 1-.556 6.588A4 4 0 1 1 12 18Z",
      key: "ep3f8r"
    }
  ],
  ["path", { d: "M15 13a4.5 4.5 0 0 1-3-4 4.5 4.5 0 0 1-3 4", key: "1p4c4q" }],
  ["path", { d: "M17.599 6.5a3 3 0 0 0 .399-1.375", key: "tmeiqw" }],
  ["path", { d: "M6.003 5.125A3 3 0 0 0 6.401 6.5", key: "105sqy" }],
  ["path", { d: "M3.477 10.896a4 4 0 0 1 .585-.396", key: "ql3yin" }],
  ["path", { d: "M19.938 10.5a4 4 0 0 1 .585.396", key: "1qfode" }],
  ["path", { d: "M6 18a4 4 0 0 1-1.967-.516", key: "2e4loj" }],
  ["path", { d: "M19.967 17.484A4 4 0 0 1 18 18", key: "159ez6" }]
]);
/**
 * @license lucide-react v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */
const Pf = Ft("CircleAlert", [
  ["circle", { cx: "12", cy: "12", r: "10", key: "1mglay" }],
  ["line", { x1: "12", x2: "12", y1: "8", y2: "12", key: "1pkeuh" }],
  ["line", { x1: "12", x2: "12.01", y1: "16", y2: "16", key: "4dfq90" }]
]);
/**
 * @license lucide-react v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */
const Tf = Ft("Download", [
  ["path", { d: "M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4", key: "ih7n3h" }],
  ["polyline", { points: "7 10 12 15 17 10", key: "2ggqvy" }],
  ["line", { x1: "12", x2: "12", y1: "15", y2: "3", key: "1vk2je" }]
]);
/**
 * @license lucide-react v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */
const Mf = Ft("FileSpreadsheet", [
  ["path", { d: "M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z", key: "1rqfz7" }],
  ["path", { d: "M14 2v4a2 2 0 0 0 2 2h4", key: "tnqrlb" }],
  ["path", { d: "M8 13h2", key: "yr2amv" }],
  ["path", { d: "M14 13h2", key: "un5t4a" }],
  ["path", { d: "M8 17h2", key: "2yhykz" }],
  ["path", { d: "M14 17h2", key: "10kma7" }]
]);
/**
 * @license lucide-react v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */
const Af = Ft("FileText", [
  ["path", { d: "M15 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7Z", key: "1rqfz7" }],
  ["path", { d: "M14 2v4a2 2 0 0 0 2 2h4", key: "tnqrlb" }],
  ["path", { d: "M10 9H8", key: "b1mrlr" }],
  ["path", { d: "M16 13H8", key: "t4e002" }],
  ["path", { d: "M16 17H8", key: "z1uh3a" }]
]);
/**
 * @license lucide-react v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */
const Of = Ft("GitBranch", [
  ["line", { x1: "6", x2: "6", y1: "3", y2: "15", key: "17qcm7" }],
  ["circle", { cx: "18", cy: "6", r: "3", key: "1h7g24" }],
  ["circle", { cx: "6", cy: "18", r: "3", key: "fqmcym" }],
  ["path", { d: "M18 9a9 9 0 0 1-9 9", key: "n2h4wq" }]
]);
/**
 * @license lucide-react v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */
const Ff = Ft("LayoutDashboard", [
  ["rect", { width: "7", height: "9", x: "3", y: "3", rx: "1", key: "10lvy0" }],
  ["rect", { width: "7", height: "5", x: "14", y: "3", rx: "1", key: "16une8" }],
  ["rect", { width: "7", height: "9", x: "14", y: "12", rx: "1", key: "1hutg5" }],
  ["rect", { width: "7", height: "5", x: "3", y: "16", rx: "1", key: "ldoo1y" }]
]);
/**
 * @license lucide-react v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */
const If = Ft("ListChecks", [
  ["path", { d: "m3 17 2 2 4-4", key: "1jhpwq" }],
  ["path", { d: "m3 7 2 2 4-4", key: "1obspn" }],
  ["path", { d: "M13 6h8", key: "15sg57" }],
  ["path", { d: "M13 12h8", key: "h98zly" }],
  ["path", { d: "M13 18h8", key: "oe0vm4" }]
]);
/**
 * @license lucide-react v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */
const Df = Ft("Play", [
  ["polygon", { points: "6 3 20 12 6 21 6 3", key: "1oa8hb" }]
]);
/**
 * @license lucide-react v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */
const $f = Ft("Settings2", [
  ["path", { d: "M20 7h-9", key: "3s1dr2" }],
  ["path", { d: "M14 17H5", key: "gfn3mx" }],
  ["circle", { cx: "17", cy: "17", r: "3", key: "18b49y" }],
  ["circle", { cx: "7", cy: "7", r: "3", key: "dfmy0x" }]
]);
/**
 * @license lucide-react v0.468.0 - ISC
 *
 * This source code is licensed under the ISC license.
 * See the LICENSE file in the root directory of this source tree.
 */
const wc = Ft("ShieldCheck", [
  [
    "path",
    {
      d: "M20 13c0 5-3.5 7.5-7.66 8.95a1 1 0 0 1-.67-.01C7.5 20.5 4 18 4 13V6a1 1 0 0 1 1-1c2 0 4.5-1.2 6.24-2.72a1.17 1.17 0 0 1 1.52 0C14.51 3.81 17 5 19 5a1 1 0 0 1 1 1z",
      key: "oel41y"
    }
  ],
  ["path", { d: "m9 12 2 2 4-4", key: "dzmm74" }]
]);
function Ai({ tone: u = "neutral", dot: m, icon: a, children: x, className: S, ...j }) {
  return /* @__PURE__ */ o.jsxs("span", { ...j, className: `ss-badge${S ? ` ${S}` : ""}`, "data-tone": u, "data-lead": m || a ? "" : void 0, children: [
    m && /* @__PURE__ */ o.jsx("span", { className: "ss-badge__dot" }),
    a,
    /* @__PURE__ */ o.jsx("span", { className: "ss-badge__label", children: x })
  ] });
}
const xc = L.createContext(!1);
function Oi() {
  const u = L.useContext(xc), [m, a] = L.useState(!1);
  return L.useEffect(() => {
    const x = window.matchMedia("(prefers-reduced-motion: reduce)"), S = () => a(x.matches);
    return S(), x.addEventListener("change", S), () => x.removeEventListener("change", S);
  }, []), u || m;
}
function qf({ delay: u = 0, children: m, ...a }) {
  const x = Oi(), [S, j] = L.useState(m);
  return L.useEffect(() => {
    if (!u || x) return j(m);
    const F = setTimeout(() => j(m), u);
    return () => clearTimeout(F);
  }, [m, u, x]), /* @__PURE__ */ o.jsx(Uf, { ...a, children: u && !x ? S : m });
}
function Uf({
  children: u,
  stagger: m = 45,
  variant: a = "roll",
  align: x,
  className: S,
  style: j
}) {
  const F = Oi(), [G, A] = L.useState({ text: u, head: 0, tail: 0, old: "", key: 0, numeric: !0 }), Y = L.useRef(null), T = L.useRef(null), J = L.useRef(null), b = () => {
    if (!T.current || !Y.current) return 0;
    const D = parseFloat(getComputedStyle(Y.current).height), C = D > 0 ? Y.current.getBoundingClientRect().height / D : 1;
    return T.current.getBoundingClientRect().width / (C || 1);
  }, [se, V] = L.useState(x ?? "start");
  L.useLayoutEffect(() => {
    if (x) return V(x);
    const D = T.current;
    if (!(D != null && D.parentElement)) return;
    let C = D;
    for (; C.parentElement && C.parentElement.childElementCount === 1 && Math.abs(C.parentElement.getBoundingClientRect().width - C.getBoundingClientRect().width) < 1; ) C = C.parentElement;
    const ce = C.parentElement;
    if (!ce) return;
    const Z = getComputedStyle(ce), pe = /flex/.test(Z.display) && Z.flexDirection.startsWith("row"), ze = () => {
      const ke = C.previousElementSibling, Te = C.getBoundingClientRect(), Re = ce.getBoundingClientRect(), ue = Math.abs(Re.right - parseFloat(Z.paddingRight) - parseFloat(Z.borderRightWidth) - Te.right) < 1, P = ke ? Te.left - ke.getBoundingClientRect().right - (parseFloat(Z.columnGap) || 0) : 0;
      return ue && P > 1;
    }, Ee = /right|end/.test(getComputedStyle(D).textAlign) || pe && C === ce.lastElementChild && (/space-between|flex-end|^end/.test(Z.justifyContent) || ze());
    V(Ee ? "end" : "start");
  }, [x]), L.useEffect(() => {
    if (F) {
      A({ text: u, head: 0, tail: 0, old: "", key: 0, numeric: !0 });
      return;
    }
    if (G.text === u) return;
    const D = G.text, C = u;
    let ce = 0;
    for (; ce < D.length && ce < C.length && D[ce] === C[ce]; ) ce++;
    let Z = 0;
    for (; Z < D.length - ce && Z < C.length - ce && D[D.length - 1 - Z] === C[C.length - 1 - Z]; ) Z++;
    const pe = /^[\d.,$€£%+\-−\s]*$/.test(D.slice(ce, D.length - Z) + C.slice(ce, C.length - Z));
    if (!pe) {
      const ke = (Te) => Te === void 0 || /\s/.test(Te);
      for (; ce > 0 && !ke(C[ce - 1]) && !ke(C[ce]); ) ce--;
      for (; Z > 0 && !ke(C[C.length - Z - 1]) && !ke(C[C.length - Z]); ) Z--;
    }
    const ze = G.key + 1;
    J.current = b(), A({ text: C, head: ce, tail: Z, old: D.slice(ce, D.length - Z), key: ze, numeric: pe });
    const Ee = setTimeout(() => A((ke) => ke.key === ze ? { ...ke, old: "" } : ke), 700);
    return () => clearTimeout(Ee);
  }, [u, F]), L.useLayoutEffect(() => {
    const D = Y.current, C = D == null ? void 0 : D.querySelector("[data-live]"), ce = D == null ? void 0 : D.querySelector("[data-out]");
    if (!D || !C) return;
    const Z = (ue) => parseFloat(getComputedStyle(ue).width) || 0, pe = Z(C);
    if (F || G.key === 0) {
      D.style.transition = "none", D.style.width = `${pe}px`, J.current = null;
      return;
    }
    const ze = b() - Z(D), Ee = J.current;
    J.current = null;
    const ke = Ee === null ? ce ? Z(ce) : 0 : Math.max(0, Ee - ze);
    if (D.style.transition = "none", D.style.width = `${ke}px`, D.offsetWidth, D.style.transition = "", a === "fade") {
      D.style.width = `${pe}px`;
      return;
    }
    const Te = Math.max(pe, ke, ce ? Z(ce) : 0);
    if (D.style.width = `${Te}px`, Te === pe) return;
    const Re = setTimeout(() => D.style.width = `${pe}px`, 360);
    return () => clearTimeout(Re);
  }, [G.key, F, F ? u : void 0]);
  const { text: X, head: B, tail: fe, old: we, key: _e, numeric: ee } = F ? { text: u, head: 0, tail: 0, old: "", key: 0, numeric: !0 } : G, he = X.slice(B, X.length - fe), ge = ee ? he.split("") : he.split(new RegExp("(?<=\\s)"));
  return /* @__PURE__ */ o.jsxs("span", { ref: T, className: `ss-roll${S ? ` ${S}` : ""}`, "data-variant": a, "data-align": se, style: j, children: [
    X.slice(0, B),
    /* @__PURE__ */ o.jsxs("span", { ref: Y, className: "ss-roll__mid", children: [
      we && /* @__PURE__ */ o.jsx("span", { className: "ss-roll__item", "data-out": !0, children: we }, `o${_e}`),
      /* @__PURE__ */ o.jsx("span", { className: "ss-roll__item", "data-live": !0, children: _e > 0 && a === "fade" ? /* @__PURE__ */ o.jsx("span", { className: "ss-roll__char", children: he }) : _e > 0 ? ge.map((D, C) => /* @__PURE__ */ o.jsx("span", { className: "ss-roll__char", style: { animationDelay: `${C * m}ms` }, children: D }, C)) : he }, `n${_e}`)
    ] }),
    X.slice(X.length - fe)
  ] });
}
function Ti({ variant: u = "secondary", size: m = "medium", icon: a, trailingIcon: x, children: S, className: j, ...F }) {
  const [G, A] = L.useState(a), [Y, T] = L.useState(!!a), J = !!a;
  return L.useLayoutEffect(() => {
    if (!J) return T(!1);
    if (A(a), Y) return;
    const b = requestAnimationFrame(() => T(!0));
    return () => cancelAnimationFrame(b);
  }, [J]), /* @__PURE__ */ o.jsxs(
    "span",
    {
      role: "button",
      "data-cursor": "pointer",
      ...F,
      className: `ss-button${j ? ` ${j}` : ""}`,
      "data-variant": u,
      "data-size": m,
      "data-leading": Y ? "" : void 0,
      "data-trailing": x ? "" : void 0,
      children: [
        G != null && /* @__PURE__ */ o.jsx("span", { className: "ss-button__icon ss-button__lead", "data-open": Y || void 0, onTransitionEnd: (b) => {
          !J && b.propertyName === "width" && A(null);
        }, children: a ?? G }),
        S != null && S !== !1 && /* @__PURE__ */ o.jsx("span", { className: "ss-button__label", children: typeof S == "string" || typeof S == "number" ? /* @__PURE__ */ o.jsx(qf, { variant: "fade", children: String(S) }) : S }),
        x && /* @__PURE__ */ o.jsx("span", { className: "ss-button__icon", children: x })
      ]
    }
  );
}
function Bf({ items: u, value: m, targets: a, className: x, style: S, ...j }) {
  const F = L.useRef(null), [G, A] = L.useState({ x: 0, w: 0 });
  return L.useLayoutEffect(() => {
    var T;
    const Y = (T = F.current) == null ? void 0 : T.children[m + 1];
    Y && A({ x: Y.offsetLeft, w: Y.offsetWidth });
  }, [m, u.length]), /* @__PURE__ */ o.jsxs("div", { ...j, ref: F, className: `ss-tabs${x ? ` ${x}` : ""}`, style: S, children: [
    /* @__PURE__ */ o.jsx("span", { className: "ss-tabs__bar", style: { transform: `translateX(${G.x}px) scaleX(${G.w})` } }),
    u.map((Y, T) => /* @__PURE__ */ o.jsx("span", { className: "ss-tabs__tab", "data-on": T === m || void 0, "data-target": a == null ? void 0 : a[T], children: Y }, T))
  ] });
}
function Wf({ open: u, reveal: m = "clip", from: a = "above", solid: x = !1, children: S, className: j, ...F }) {
  const [G, A] = L.useState(!1), [Y, T] = L.useState(!1), J = L.useRef(null), b = L.useRef(!0), se = L.useRef(S), [V, X] = L.useState(!0);
  return u && (se.current = S), L.useLayoutEffect(() => {
    var we;
    const B = ((we = J.current) == null ? void 0 : we.scrollHeight) ?? 0;
    if (B && T(B > 44), b.current) return void (b.current = !1);
    A(!0), u || X(!1);
    const fe = setTimeout(() => {
      A(!1), X(!0);
    }, 900);
    return () => clearTimeout(fe);
  }, [u]), /* @__PURE__ */ o.jsx(
    "div",
    {
      ...F,
      className: `ss-collapse${j ? ` ${j}` : ""}`,
      "data-open": u || void 0,
      "data-reveal": m,
      "data-solid": x || void 0,
      "data-from": m === "drop" ? a : void 0,
      "data-moving": G || void 0,
      "data-tall": Y || void 0,
      onTransitionEnd: (B) => {
        var fe;
        B.target === B.currentTarget && B.propertyName === "grid-template-rows" && (A(!1), X(!0)), (fe = F.onTransitionEnd) == null || fe.call(F, B);
      },
      children: /* @__PURE__ */ o.jsx("div", { ref: J, className: "ss-collapse__inner", "data-crop": m === "clip" || void 0, children: m === "drop" ? /* @__PURE__ */ o.jsx("div", { className: "ss-collapse__glide", children: u || V ? S : se.current }) : u || V ? S : se.current })
    }
  );
}
const Hf = "012345678901234567890123456789".split(""), Li = 10, Vf = (u) => {
  const m = /^(.*\d)(\s*)([^\d\s.,]+)$/.exec(u);
  return m ? { head: m[1], space: m[2].length > 0, unit: m[3] } : { head: u, space: !1, unit: "" };
}, uc = (u) => {
  const m = [];
  for (let a = u.length - 1; a >= 0; a--) {
    const x = u[a];
    x >= "0" && x <= "9" && m.push(Number(x));
  }
  return m;
};
function Qf({ value: u, format: m = (G) => Math.round(G).toLocaleString("en-US"), duration: a = 700, stagger: x = 45, className: S, style: j, ...F }) {
  const G = Oi(), A = L.useRef(null), Y = m(u), { head: T, space: J, unit: b } = Vf(Y), se = T.split(""), V = uc(Y), [X, B] = L.useState(() => V.map((ee) => Li + ee)), fe = L.useRef({ text: Y, value: u, idx: X });
  fe.current.idx = X;
  const we = L.useRef(!1);
  L.useLayoutEffect(() => {
    const ee = A.current;
    if (!ee) return;
    const he = fe.current;
    if (he.text === Y) return;
    const ge = G || a <= 0 || !!ee.closest("[data-instant], [data-offscreen]"), D = uc(he.text), C = u >= he.value, ce = V.map((Z, pe) => {
      const ze = D[pe], Ee = he.idx[pe];
      return ze === void 0 || Ee === void 0 || ge ? Li + Z : ze === Z ? Ee : C ? Ee + (Z - ze + 10) % 10 : Ee - (ze - Z + 10) % 10;
    });
    if (ee.toggleAttribute("data-snap", ge), !ge) {
      for (const Z of Array.from(ee.querySelectorAll(".ss-count__strip"))) getComputedStyle(Z).transform;
      ee.setAttribute("data-rolling", "");
    }
    fe.current = { text: Y, value: u, idx: ce }, B(ce);
  }, [Y, u, G, a]), L.useEffect(() => {
    const ee = A.current;
    if (!ee || !ee.hasAttribute("data-rolling")) return;
    const he = window.setTimeout(() => {
      ee.setAttribute("data-snap", ""), we.current = !0;
      const ge = V.map((D) => Li + D);
      fe.current.idx = ge, B(ge), ee.removeAttribute("data-rolling");
    }, a + x * V.length + 60);
    return () => window.clearTimeout(he);
  }, [X]), L.useLayoutEffect(() => {
    const ee = A.current;
    if (!(!ee || !we.current)) {
      we.current = !1;
      for (const he of Array.from(ee.querySelectorAll(".ss-count__strip"))) getComputedStyle(he).transform;
      ee.removeAttribute("data-snap");
    }
  }, [X]);
  let _e = V.length;
  return /* @__PURE__ */ o.jsxs("span", { ...F, ref: A, className: `ss-count${S ? ` ${S}` : ""}`, style: j, "aria-label": Y, children: [
    se.map((ee, he) => {
      if (ee < "0" || ee > "9") return /* @__PURE__ */ o.jsx("span", { className: "ss-count__char", "aria-hidden": !0, children: ee }, `s${he}-${ee}`);
      const ge = --_e, D = X[ge] ?? Li + Number(ee);
      return /* @__PURE__ */ o.jsx("span", { className: "ss-count__digit", "data-crop": !0, "aria-hidden": !0, children: /* @__PURE__ */ o.jsx(
        "span",
        {
          className: "ss-count__strip",
          style: { transform: `translateY(${-D}em)`, transitionDuration: `${a}ms`, transitionDelay: `${ge * x}ms` },
          children: Hf.map((C, ce) => /* @__PURE__ */ o.jsx("span", { children: C }, ce))
        }
      ) }, `d${ge}`);
    }),
    b && /* @__PURE__ */ o.jsx("span", { className: "ss-count__unit", "data-space": J || void 0, "aria-hidden": !0, children: b })
  ] });
}
var ac = yc();
const Kf = { cmd: "⌘", shift: "⇧", alt: "⌥", option: "⌥", ctrl: "⌃", enter: "↵", return: "↵", esc: "esc", tab: "⇥", up: "↑", down: "↓", left: "←", right: "→", backspace: "⌫" }, Gf = (u) => u.split("+").map((m) => Kf[m.trim().toLowerCase()] ?? m.trim().toUpperCase());
function Yf({ rows: u, at: m }) {
  return /* @__PURE__ */ o.jsx(o.Fragment, { children: u.map(
    (a) => a && /* @__PURE__ */ o.jsx("div", { className: "ss-keys", "data-show": a.show, "data-at": m, "aria-hidden": !0, children: a.caps.map((x, S) => /* @__PURE__ */ o.jsx("kbd", { className: "ss-key", "data-down": a.down, children: x }, S)) }, a.id)
  ) });
}
const kc = { x: 0, y: 0, width: 0, height: 0 }, Sc = (u) => typeof u == "string" ? u : "at" in u ? u.at : null, Xf = (u, m) => (u == null ? void 0 : u.offsetWidth) && u.getBoundingClientRect().width / u.offsetWidth || m || 1;
function _o(u, m) {
  const a = u.getBoundingClientRect();
  return { left: a.left, top: a.top, scale: u.offsetWidth && a.width / u.offsetWidth || m || 1, borderX: u.clientLeft, borderY: u.clientTop };
}
function xl(u, m, a, x = _o(u, a)) {
  const S = m.getBoundingClientRect(), { scale: j } = x;
  return { x: (S.left - x.left) / j - x.borderX, y: (S.top - x.top) / j - x.borderY, width: S.width / j, height: S.height / j };
}
function Zf(u, m, a, x = _o(u, a)) {
  const S = xl(u, m, a, x), j = getComputedStyle(m), F = j.transform, G = F && F !== "none" ? F.match(/^matrix\(([^)]+)\)$/) : null;
  if (!G) return S;
  const [A, Y, T, J, b, se] = G[1].split(",").map(Number);
  if (Y || T || b || se || !A || !J) return S;
  const V = S.width / A, X = S.height / J, [B, fe] = j.transformOrigin.split(" ").map(parseFloat);
  return { x: S.x - B * (1 - A), y: S.y - fe * (1 - J), width: V, height: X };
}
const Jf = (u) => {
  const m = getComputedStyle(u);
  return m.transform !== "none" || m.translate && m.translate !== "none" || m.scale && m.scale !== "none" || m.rotate && m.rotate !== "none";
};
function bf(u, m) {
  let a = !0;
  for (let F = m; F && F !== u; F = F.parentElement) if (Jf(F)) {
    a = !1;
    break;
  }
  if (a) return xl(u, m, 1);
  let x = 0, S = 0, j = m;
  for (; j && j !== u; ) {
    x += j.offsetLeft, S += j.offsetTop;
    const F = j.offsetParent;
    if (!F || !u.contains(F)) break;
    j = F, j !== u && (x += j.clientLeft - j.scrollLeft, S += j.clientTop - j.scrollTop);
  }
  return { x, y: S, width: m.offsetWidth, height: m.offsetHeight };
}
function cc(u, m) {
  const a = Object.keys(u);
  return a.length !== Object.keys(m).length ? !1 : a.every((x) => {
    const S = u[x], j = m[x];
    return j && Math.abs(S.x - j.x) < 0.5 && Math.abs(S.y - j.y) < 0.5 && Math.abs(S.width - j.width) < 0.5 && Math.abs(S.height - j.height) < 0.5;
  });
}
function jc(u) {
  const m = u.parentElement;
  if (!(m != null && m.classList.contains("ss-scroller"))) return;
  const a = u.clientHeight, x = u.scrollHeight, S = x > a ? Math.max(24, a / x * a) : 0, j = x > a ? u.scrollTop / (x - a) * (a - S) : 0;
  m.style.setProperty("--ss-thumb-h", `${S}px`), m.style.setProperty("--ss-thumb-y", `${j}px`);
}
const e0 = {
  /** Moves inside a shot (push-in, pan, a long cursor trip): peak at about 40%, long soft tail. 1.4 to 2.7 s. */
  house: [0.65, 0, 0.1, 1],
  /** The outgoing half of a move that ends in a cut: accelerates into it. */
  through: [0.8, 0, 0.1, 1],
  /** The incoming half after a cut: arrives at speed, settles. 0.6 to 0.8 s (1.6 s for a big pull-out). */
  settle: [0.05, 0.85, 0.3, 1],
  /** A cursor arriving from off-frame, already moving. */
  enter: [0.1, 0.8, 0.3, 0.95],
  /** One long cursor trip across the frame. */
  trip: [0.78, 0, 0.17, 1],
  /** The kit's camera push-in (Camera). */
  camera: [0.45, 0, 0.1, 1]
};
function t0(u) {
  const [m, a, x, S] = e0[u], j = 3 * m, F = 3 * (x - m) - j, G = 1 - j - F, A = 3 * a, Y = 3 * (S - a) - A, T = 1 - A - Y, J = (se) => ((G * se + F) * se + j) * se, b = (se) => (3 * G * se + 2 * F) * se + j;
  return (se) => {
    if (se <= 0) return 0;
    if (se >= 1) return 1;
    let V = se;
    for (let X = 0; X < 8; X++) {
      const B = b(V);
      if (Math.abs(B) < 1e-6) break;
      const fe = V - (J(V) - se) / B;
      if (fe < 0 || fe > 1) break;
      V = fe;
    }
    if (Math.abs(J(V) - se) > 1e-6) {
      let X = 0, B = 1;
      for (let fe = 0; fe < 40; fe++)
        V = (X + B) / 2, J(V) < se ? X = V : B = V;
    }
    return ((T * V + Y) * V + A) * V;
  };
}
function Ec() {
  try {
    return !1;
  } catch {
    return !0;
  }
}
function Mr(u) {
  Ec() && console.warn(`[stageshow] ${u}`);
}
const Pr = (u, m, a) => Math.min(a, Math.max(m, u)), Mi = (u) => u < 0.5 ? 4 * u * u * u : 1 - Math.pow(-2 * u + 2, 3) / 2, n0 = (u) => {
  const m = Math.sin(u * 12.9898) * 43758.5453;
  return m - Math.floor(m);
}, dc = (u) => {
  u && window.setTimeout(() => u.removeAttribute("data-touching"), 240);
};
class Tr extends Error {
}
function r0(u, m) {
  const { rootRef: a, cursorRef: x, pos: S, hovered: j, kindRef: F, keysRef: G, dragging: A, autoUsed: Y, autoRef: T, scaleRef: J, speed: b, layout: se, cursor: V, resolve: X, place: B, remeasure: fe, ripple: we, setState: _e, setKind: ee, setKeys: he, setLastKeys: ge } = m, D = t0("enter"), C = () => {
    if (u.aborted) throw new Tr();
  }, ce = (c, p) => new Promise((y, k) => {
    C();
    const E = () => {
      p(I), u.removeEventListener("abort", E), k(new Tr());
    }, I = c(() => {
      u.removeEventListener("abort", E), u.aborted ? k(new Tr()) : y();
    });
    u.addEventListener("abort", E, { once: !0 });
  }), Z = () => ce((c) => requestAnimationFrame(c), cancelAnimationFrame), pe = (c) => ce((p) => setTimeout(p, c / b), clearTimeout), ze = (c) => {
    let p = !0;
    const y = () => {
      p && (p = !1, u.removeEventListener("abort", y), c());
    };
    return u.addEventListener("abort", y, { once: !0 }), y;
  }, Ee = async (c, p) => {
    const y = performance.now(), k = c / b;
    for (; ; ) {
      C();
      const E = Math.min(1, (performance.now() - y) / k);
      if (p(E), E === 1) return;
      await Z();
    }
  }, ke = (c) => {
    const p = [];
    for (let y = c; y && y !== a.current; y = y.parentElement) y.hasAttribute("data-target") && p.push(y);
    return p;
  }, Te = (c) => {
    const p = a.current;
    if (!p) return;
    const y = p.querySelectorAll("[data-cursor]");
    if (!y.length && !Y.current) return;
    y.length && (Y.current = !0);
    const k = p.getBoundingClientRect(), E = k.width / p.offsetWidth || 1, I = p.dataset.cursorBase ?? "pointer";
    let K = I;
    p.setAttribute("data-hit", "");
    const re = document.elementsFromPoint(k.left + c.x * E, k.top + c.y * E);
    p.removeAttribute("data-hit");
    const te = re.find((ne) => {
      if (!p.contains(ne) || ne.closest(".ss-cursor, .ss-keys, .ss-ripple") || getComputedStyle(ne).pointerEvents === "none" && !ne.closest('[data-cursor], [data-target], button, a[href], [role="button"], [role="menuitem"], [role="option"], [role="tab"]')) return !1;
      let de = 1;
      for (let ye = ne; ye && ye !== p.parentElement; ye = ye.parentElement) {
        const Me = getComputedStyle(ye);
        if (Me.visibility === "hidden") return !1;
        de *= Number(Me.opacity);
      }
      return de > 0.15;
    });
    if (te) {
      const ne = te.closest('[data-cursor], button, a[href], [role="button"], [role="menuitem"], [role="option"], [role="tab"]');
      K = ne && p.contains(ne) && ne.dataset.cursor ? ne.dataset.cursor : I, K !== F.current && ee(K);
      return;
    }
    y.forEach((ne) => {
      const de = ne.getBoundingClientRect(), ye = (de.left - k.left) / E, Me = (de.top - k.top) / E;
      c.x >= ye && c.x <= ye + de.width / E && c.y >= Me && c.y <= Me + de.height / E && (K = ne.dataset.cursor);
    }), K !== F.current && ee(K);
  };
  T.current = Te, A.current || Te(S.current);
  const Re = (c) => {
    if (j.current === c) return;
    const p = ke(c);
    ke(j.current).forEach((y) => p.includes(y) || y.removeAttribute("data-hover")), p.forEach((y) => y.setAttribute("data-hover", "")), j.current = c;
  };
  let ue = G.current.id, P = 0;
  const H = (c) => {
    var y;
    const p = Sc(c);
    return p === null ? null : ((y = a.current) == null ? void 0 : y.querySelector(`[data-target="${p}"]`)) ?? null;
  }, M = {
    get signal() {
      return u;
    },
    put(c) {
      u.aborted || _e((p) => ({ ...p, ...typeof c == "function" ? c(p) : c }));
    },
    async set(c) {
      var p;
      C(), M.put(c), await Z(), await Z(), (p = T.current) == null || p.call(T, S.current), C();
    },
    wait: async (c) => {
      C(), await pe(c);
    },
    rect: (c, p) => {
      const y = a.current, k = y == null ? void 0 : y.querySelector(`[data-target="${c}"]`);
      return !y || !k ? (Mr(`no element with data-target="${c}"`), kc) : p != null && p.layout ? bf(y, k) : xl(y, k, J.current);
    },
    center: (c) => X(c),
    caret(c, p) {
      P++;
      const y = H(c), k = a.current;
      if (!y || !k) return 0;
      const E = k.getBoundingClientRect(), I = E.width / k.offsetWidth || 1, K = E.left + p.x * I, re = E.top + p.y * I, te = [], ne = document.createTreeWalker(y, NodeFilter.SHOW_TEXT), de = document.createRange();
      let ye = 0;
      const Me = (Oe) => {
        for (let tt = Oe.parentElement; tt; tt = tt === y ? null : tt.parentElement) {
          const Fe = getComputedStyle(tt);
          if (Fe.opacity === "0" || Fe.visibility === "hidden" || Fe.display === "none") return !0;
        }
        return !1;
      };
      for (let Oe = ne.nextNode(); Oe; Oe = ne.nextNode()) {
        const tt = Oe.textContent ?? "";
        if (!Me(Oe)) {
          for (let Fe = 0; Fe < tt.length; Fe++) {
            de.setStart(Oe, Fe), de.setEnd(Oe, Fe + 1);
            const xe = de.getBoundingClientRect();
            (xe.width || xe.height) && te.push({ left: xe.left, right: xe.right, mid: (xe.left + xe.right) / 2, top: xe.top, bottom: xe.bottom, at: ye + Fe });
          }
          ye += tt.length;
        }
      }
      if (!te.length || re < te[0].top) return 0;
      if (re > te[te.length - 1].bottom) return ye;
      let Ge = te[0];
      for (const Oe of te) Math.abs((Oe.top + Oe.bottom) / 2 - re) < Math.abs((Ge.top + Ge.bottom) / 2 - re) && (Ge = Oe);
      const Ce = te.filter((Oe) => Math.abs(Oe.top - Ge.top) < (Ge.bottom - Ge.top) / 2), ln = Ce.find((Oe) => Oe.mid > K);
      return ln ? ln.at : Ce[Ce.length - 1].at + 1;
    },
    async move(c, p) {
      C();
      const y = { ...S.current }, k = X(c), E = Math.hypot(k.x - y.x, k.y - y.y);
      if (E < 0.5) return Re(H(c));
      const I = ke(H(c));
      Re(ke(j.current).find((ye) => I.includes(ye)) ?? null);
      const K = (p == null ? void 0 : p.duration) ?? Pr(260 + E * 0.9, 300, 650), re = Mi, te = Math.min(E * 0.08, 24), ne = -(k.y - y.y) / E, de = (k.x - y.x) / E;
      await Ee(K, (ye) => {
        const Me = re(ye), Ge = Math.sin(Math.PI * Me) * te, Ce = p != null && p.path ? p.path(Me, y, k) : { x: y.x + (k.x - y.x) * Me + ne * Ge, y: y.y + (k.y - y.y) * Me + de * Ge };
        B(Ce), Te(Ce), p != null && p.onMove && ac.flushSync(() => p.onMove(Ce, y, ye));
      }), C(), Re(H(c));
    },
    async click(c, p) {
      C(), c !== void 0 && (await M.move(c), await pe(120)), C();
      const y = c !== void 0 ? H(c) : j.current, k = x.current, E = (V == null ? void 0 : V.style) === "touch", I = ze(() => {
        k == null || k.removeAttribute("data-pressed"), y == null || y.removeAttribute("data-pressed"), E && dc(k);
      });
      try {
        E && (k == null || k.setAttribute("data-touching", ""), await pe(140), C());
        for (let K = 0; K < (p != null && p.double ? 2 : 1); K++)
          K && await pe(70), C(), k == null || k.setAttribute("data-pressed", "true"), V != null && V.ripple && we(S.current), y == null || y.setAttribute("data-pressed", p != null && p.right ? "right" : ""), await pe(p != null && p.double ? 80 : 100), C(), k == null || k.removeAttribute("data-pressed"), y == null || y.removeAttribute("data-pressed");
      } finally {
        I();
      }
    },
    async scroll(c, p, y) {
      var te, ne;
      C();
      const k = H(c);
      if (!k) return;
      const E = k.scrollTop;
      let I = typeof p == "number" ? p : E;
      if (typeof p == "string") {
        const de = H(p);
        de && (I = E + (de.getBoundingClientRect().top - k.getBoundingClientRect().top) / Xf(a.current, J.current) - ((y == null ? void 0 : y.offset) ?? 0));
      }
      if (I = Pr(I, 0, k.scrollHeight - k.clientHeight), V) {
        const de = xl(a.current, k, J.current || 1), ye = S.current;
        ye.x >= de.x + 8 && ye.x <= de.x + de.width - 8 && ye.y >= de.y + 8 && ye.y <= de.y + de.height - 8 || (await this.move({ x: de.x + de.width * 0.6, y: de.y + de.height * 0.55 }), await this.wait(120));
      }
      const K = (te = k.parentElement) != null && te.classList.contains("ss-scroller") ? k.parentElement : null;
      K == null || K.setAttribute("data-scrolling", "");
      const re = ze(() => K == null ? void 0 : K.removeAttribute("data-scrolling"));
      try {
        await Ee((y == null ? void 0 : y.duration) ?? Pr(420 + Math.abs(I - E) * 1.2, 500, 1400), (de) => {
          k.scrollTop = E + (I - E) * Mi(de), k.toggleAttribute("data-scrolled", k.scrollTop > 0.5), jc(k);
        }), C();
      } finally {
        re();
      }
      fe(), (ne = T.current) == null || ne.call(T, S.current);
    },
    async snap(c, p) {
      var E;
      C();
      const y = p ? (E = a.current) == null ? void 0 : E.querySelector(`[data-target="${p}"]`) : a.current;
      y == null || y.setAttribute("data-instant", "");
      const k = ze(() => y == null ? void 0 : y.removeAttribute("data-instant"));
      try {
        M.put(c), await Z(), await Z(), C();
      } finally {
        k();
      }
    },
    async key(c) {
      C();
      const p = Gf(c), y = ++ue, k = G.current;
      ge(k.caps.length ? { ...k, show: !1, down: !1 } : null), he({ id: y, caps: p, show: !1, down: !1 }), await Z(), await Z(), C(), he({ id: y, caps: p, show: !0, down: !1 }), await pe(180), C(), he({ id: y, caps: p, show: !0, down: !0 }), await pe(140), C(), he({ id: y, caps: p, show: !0, down: !1 }), pe(600).then(() => {
        ue === y && !u.aborted && he({ id: y, caps: p, show: !1, down: !1 });
      }, (E) => {
        E instanceof Tr || console.error("[stageshow] script error", E);
      });
    },
    async stagger(c, p, y = 60) {
      await Promise.all(
        c.map(async (k, E) => {
          E && await pe(y * E), C(), await p(k, E);
        })
      );
    },
    mark(c) {
      var p;
      u.aborted || (p = a.current) == null || p.setAttribute("data-mark", c);
    },
    async cursor(c) {
      C(), ee(c), await Z();
    },
    async type(c, p, y) {
      const k = (y == null ? void 0 : y.interval) ?? 35;
      for (let E = 0; E <= p.length; E++)
        C(), _e((I) => ({ ...I, [c]: p.slice(0, E) })), await pe(k * (0.7 + 0.6 * n0(E)));
    },
    place(c) {
      var y;
      if (u.aborted) return;
      const p = X(c);
      B(p), (y = T.current) == null || y.call(T, p);
    },
    async enter(c, p) {
      C();
      const y = X(c), k = a.current, E = { x: 0, y: 0, w: k.offsetWidth, h: k.offsetHeight }, I = 40, K = [y.x - E.x, E.x + E.w - y.x, y.y - E.y, E.y + E.h - y.y], re = K.indexOf(Math.min(...K)), te = re === 0 ? { x: E.x - I, y: y.y + E.h * 0.12 } : re === 1 ? { x: E.x + E.w + I * 0.4, y: y.y + E.h * 0.12 } : re === 2 ? { x: y.x - E.w * 0.06, y: E.y - I } : { x: y.x + E.w * 0.06, y: E.y + E.h + I * 0.4 };
      B(te), Re(null), await Ee((p == null ? void 0 : p.duration) ?? 700, (ne) => {
        const de = D(ne), ye = { x: te.x + (y.x - te.x) * de, y: te.y + (y.y - te.y) * de };
        B(ye), Te(ye);
      }), C(), Re(H(c));
    },
    async drag(c, p, y) {
      var Oe, tt, Fe;
      C();
      const k = { ...S.current }, E = X(c), I = Math.hypot(E.x - k.x, E.y - k.y);
      Re(null);
      const K = F.current, re = K === "ibeam" || K === "crosshair", te = !re && (y == null ? void 0 : y.cursor) !== "preserve", ne = (V == null ? void 0 : V.style) === "touch", de = (xe) => {
        const Et = 1.1428571428571428;
        return xe < 0.25 ? xe * xe / (2 * 0.25) * Et : (xe - 0.25 / 2) * Et;
      };
      ne && ((Oe = x.current) == null || Oe.setAttribute("data-touching", ""), await pe(140), C());
      const ye = ne ? ((tt = x.current) == null ? void 0 : tt.querySelector(".ss-cursor__streak")) ?? null : null, Me = [], Ge = (xe) => {
        Me.unshift({ ...xe }), Me.length > 9 && Me.pop();
        const pt = Me[Me.length - 1], Et = xe.x - pt.x, It = xe.y - pt.y, Dt = Math.min(Math.hypot(Et, It), 100);
        ye && (ye.style.width = `${Dt}px`, ye.style.left = `${-Dt}px`, ye.style.transform = `rotate(${Math.atan2(It, Et)}rad)`);
      };
      A.current = !0;
      const Ce = x.current, ln = ze(() => {
        A.current = !1, Ce == null || Ce.removeAttribute("data-pressed"), Ce == null || Ce.removeAttribute("data-swiping"), ne && dc(Ce);
      });
      try {
        Ce == null || Ce.setAttribute("data-pressed", "true"), await pe(ne ? 170 : 60), ne && (ye && (ye.style.width = "0px"), Ce == null || Ce.setAttribute("data-swiping", "")), C(), te && !ne && ee("grab"), ne || await pe(70), C(), Ce == null || Ce.removeAttribute("data-pressed");
        const xe = re ? 0 : Math.min(I * 0.06, 18), pt = I ? -(E.y - k.y) / I : 0, Et = I ? (E.x - k.x) / I : 0, It = re && Math.abs(E.y - k.y) > 6;
        It && E.y > k.y && E.x < k.x - 2 && Mr("a text selection that ends left of where it starts overshoots and shrinks back; select text that starts a line, or fits on one");
        const Dt = P;
        await Ee(ne ? (y == null ? void 0 : y.duration) ?? Pr(180 + I * 0.5, 240, 300) : (y == null ? void 0 : y.duration) ?? Pr(360 + I * 1.1, 450, 900), (sn) => {
          var Yt;
          const ht = ne ? de(sn) : Mi(sn), on = Math.sin(Math.PI * ht) * xe, Gt = It ? 1 - (1 - ht) * (1 - ht) : ht, xn = It ? ht * ht : ht, nt = ((Yt = y == null ? void 0 : y.path) == null ? void 0 : Yt.call(y, ht, k, E)) ?? { x: k.x + (E.x - k.x) * xn + pt * on, y: k.y + (E.y - k.y) * Gt + Et * on };
          ac.flushSync(() => p == null ? void 0 : p(nt, k, sn)), B(nt), ne && Ge(nt);
        }), re && p && P === Dt && Mr("selection drift: a text selection drag never read a.caret(), so the highlight is not under the I-beam; set it from a.caret(name, at) in onMove"), C(), te && !ne && ee(K === "grab" ? "pointer" : K);
      } finally {
        ln();
      }
      (Fe = T.current) == null || Fe.call(T, E);
    },
    layout: se
  };
  for (const c of Object.keys(M)) {
    const p = M[c];
    typeof p == "function" && (M[c] = (...y) => {
      const k = p.apply(M, y);
      return k instanceof Promise && k.catch((E) => {
        E instanceof Tr || console.error("[stageshow] script error", E);
      }), k;
    });
  }
  return M;
}
function l0(u, m, a, x) {
  const S = Object.keys(m).filter(
    (j) => JSON.stringify(u[j]) !== JSON.stringify(m[j])
  );
  S.length && Mr(`loop seam: state still differs from initial at the end of the script (${S.join(", ")})`), x && Math.hypot(a.x - x.x, a.y - x.y) > 1 && Mr("loop seam: cursor does not end where it starts");
}
function i0() {
  return /* @__PURE__ */ o.jsx("svg", { height: "24", width: "24", viewBox: "0 0 32 32", fill: "none", children: /* @__PURE__ */ o.jsxs("g", { transform: "translate(10 7)", children: [
    /* @__PURE__ */ o.jsx("path", { d: "m6.148 18.473 1.863-1.003 1.615-.839-2.568-4.816h4.332l-11.379-11.408v16.015l3.316-3.221z", fill: "#fff" }),
    /* @__PURE__ */ o.jsx("path", { d: "m6.431 17 1.765-.941-2.775-5.202h3.604l-8.025-8.043v11.188l2.53-2.442z", fill: "#000" })
  ] }) });
}
function s0() {
  return /* @__PURE__ */ o.jsxs("svg", { width: "10", height: "16", viewBox: "0 0 10 16", fill: "none", overflow: "visible", children: [
    /* @__PURE__ */ o.jsx("path", { d: "M3 1H7M3 15H7M5 1V15", style: { stroke: "var(--ss-cursor-edge, #fff)" }, strokeWidth: "2.6", strokeLinecap: "round" }),
    /* @__PURE__ */ o.jsx("path", { d: "M3 1H7M3 15H7M5 1V15", style: { stroke: "var(--ss-cursor-line, #000)" }, strokeWidth: "1", strokeLinecap: "round" })
  ] });
}
function o0() {
  return /* @__PURE__ */ o.jsxs("svg", { width: "17", height: "17", viewBox: "0 0 17 17", fill: "none", overflow: "visible", children: [
    /* @__PURE__ */ o.jsx("path", { d: "M8.5 0V17M0 8.5H17", style: { stroke: "var(--ss-cursor-edge, #fff)" }, strokeWidth: "2.6" }),
    /* @__PURE__ */ o.jsx("path", { d: "M8.5 0V17M0 8.5H17", style: { stroke: "var(--ss-cursor-line, #000)" }, strokeWidth: "1" })
  ] });
}
function u0() {
  return /* @__PURE__ */ o.jsxs("svg", { width: "26", height: "26", viewBox: "0 0 32 32", fill: "none", children: [
    /* @__PURE__ */ o.jsx(
      "path",
      {
        d: "M10.6 6a1.7 1.7 0 0 1 3.4 0v6.6a1.3 1.3 0 0 1 2.6 0v.7a1.3 1.3 0 0 1 2.6 0v.7a1.3 1.3 0 0 1 2.6 0V19c0 3.1-2 5.6-5 5.6h-2.6c-2 0-3.3-.9-4.4-2.4l-3.1-4.1c-.6-.9-.4-2 .5-2.5.8-.4 1.7-.2 2.3.5l1.1 1.4V6Z",
        fill: "#fff",
        stroke: "#000",
        strokeWidth: "1.1",
        strokeLinejoin: "round"
      }
    ),
    /* @__PURE__ */ o.jsx("path", { d: "M14 12.6v3.6M16.6 13.3v3M19.2 14v2.6", stroke: "#000", strokeWidth: "1", strokeLinecap: "round" })
  ] });
}
function a0() {
  return /* @__PURE__ */ o.jsx("svg", { width: "26", height: "26", viewBox: "0 0 32 32", fill: "none", children: /* @__PURE__ */ o.jsxs("g", { transform: "translate(7 6)", children: [
    /* @__PURE__ */ o.jsx("path", { d: "m4.5557 8.5742c-.098-.375-.196-.847-.406-1.552-.167-.557-.342-.859-.47-1.233-.155-.455-.303-.721-.496-1.181-.139-.329-.364-1.048-.457-1.44-.119-.509.033-.924.244-1.206.253-.339.962-.49 1.357-.351.371.13.744.512.916.788.288.46.357.632.717 1.542.393.992.564 1.918.611 2.231l.085.452c-.001-.04-.043-1.122-.044-1.162-.035-1.029-.06-1.823-.038-2.939.002-.126.064-.587.084-.715.078-.5.305-.8.673-.979.412-.201.926-.215 1.401-.017.423.173.626.55.687 1.022.014.109.094.987.093 1.107-.013 1.025.006 1.641.015 2.174.004.231.003 1.625.017 1.469.061-.656.094-3.189.344-3.942.144-.433.405-.746.794-.929.431-.203 1.113-.07 1.404.243.285.305.446.692.482 1.153.032.405-.019.897-.02 1.245 0 .867-.021 1.324-.037 2.121-.001.038-.015.298.023.182.094-.28.188-.542.266-.745.049-.125.241-.614.359-.859.114-.234.211-.369.415-.688.2-.313.415-.448.668-.561.54-.235 1.109.112 1.301.591.086.215.009.713-.028 1.105-.061.647-.254 1.306-.352 1.648-.128.447-.274 1.235-.34 1.601-.072.394-.234 1.382-.359 1.82-.086.301-.371.978-.652 1.384 0 0-1.074 1.25-1.192 1.812-.117.563-.078.567-.101.965-.024.399.121.923.121.923s-.802.104-1.234.034c-.391-.062-.875-.841-1-1.078-.172-.328-.539-.265-.682-.023-.225.383-.709 1.07-1.051 1.113-.668.084-2.054.03-3.139.02 0 0 .185-1.011-.227-1.358-.305-.26-.83-.784-1.144-1.06l-.832-.921c-.284-.36-.629-1.093-1.243-1.985-.348-.504-1.027-1.085-1.284-1.579-.223-.425-.331-.954-.19-1.325.225-.594.675-.897 1.362-.832.519.05.848.206 1.238.537.225.19.573.534.75.748.163.195.203.276.377.509.23.307.302.459.214.121", fill: "#fff" }),
    /* @__PURE__ */ o.jsxs("g", { stroke: "#000", strokeLinecap: "round", strokeWidth: ".75", children: [
      /* @__PURE__ */ o.jsx("path", { d: "m4.5557 8.5742c-.098-.375-.196-.847-.406-1.552-.167-.557-.342-.859-.47-1.233-.155-.455-.303-.721-.496-1.181-.139-.329-.364-1.048-.457-1.44-.119-.509.033-.924.244-1.206.253-.339.962-.49 1.357-.351.371.13.744.512.916.788.288.46.357.632.717 1.542.393.992.564 1.918.611 2.231l.085.452c-.001-.04-.043-1.122-.044-1.162-.035-1.029-.06-1.823-.038-2.939.002-.126.064-.587.084-.715.078-.5.305-.8.673-.979.412-.201.926-.215 1.401-.017.423.173.626.55.687 1.022.014.109.094.987.093 1.107-.013 1.025.006 1.641.015 2.174.004.231.003 1.625.017 1.469.061-.656.094-3.189.344-3.942.144-.433.405-.746.794-.929.431-.203 1.113-.07 1.404.243.285.305.446.692.482 1.153.032.405-.019.897-.02 1.245 0 .867-.021 1.324-.037 2.121-.001.038-.015.298.023.182.094-.28.188-.542.266-.745.049-.125.241-.614.359-.859.114-.234.211-.369.415-.688.2-.313.415-.448.668-.561.54-.235 1.109.112 1.301.591.086.215.009.713-.028 1.105-.061.647-.254 1.306-.352 1.648-.128.447-.274 1.235-.34 1.601-.072.394-.234 1.382-.359 1.82-.086.301-.371.978-.652 1.384 0 0-1.074 1.25-1.192 1.812-.117.563-.078.567-.101.965-.024.399.121.923.121.923s-.802.104-1.234.034c-.391-.062-.875-.841-1-1.078-.172-.328-.539-.265-.682-.023-.225.383-.709 1.07-1.051 1.113-.668.084-2.054.03-3.139.02 0 0 .185-1.011-.227-1.358-.305-.26-.83-.784-1.144-1.06l-.832-.921c-.284-.36-.629-1.093-1.243-1.985-.348-.504-1.027-1.085-1.284-1.579-.223-.425-.331-.954-.19-1.325.225-.594.675-.897 1.362-.832.519.05.848.206 1.238.537.225.19.573.534.75.748.163.195.203.276.377.509.23.307.302.459.214.121", strokeLinejoin: "round" }),
      /* @__PURE__ */ o.jsx("path", { d: "m11.566 12.734v-3.459" }),
      /* @__PURE__ */ o.jsx("path", { d: "m9.551 12.746-.016-3.473" }),
      /* @__PURE__ */ o.jsx("path", { d: "m7.555 9.305.021 3.426" })
    ] })
  ] }) });
}
function c0() {
  return /* @__PURE__ */ o.jsx("svg", { width: "30", height: "30", viewBox: "0 0 32 32", fill: "none", children: /* @__PURE__ */ o.jsxs("g", { transform: "translate(8 9)", children: [
    /* @__PURE__ */ o.jsx("path", { d: "m3.44281398 1.68449726c-.74326136.27630142-1.05584685.8131257-1.07636853 1.38003696-.01344897.37336893.06665513.72649286.23114214 1.18694303-.02596219-.07267623.09676488.29282004.12116236.37362273.05052942.16918921-.4865367-.05865774-.81377307.00741883-.36363321.07113868-.84783757.38332307-1.10006887.79754775-.29643467.48542737-.3109609 1.04368567-.08235979 2.04824266.12491868.54736183.36572145 1.00836814.71076689 1.44594879.15329951.1944118.5713628.64726015.60307236.6875974l.84854343.94062339c.15080214.1358526.25794954.2361946.57590427.5380259.3147558.2987762.4647038.4380078.60308951.555976.05846214.0492474.10784267.1797116.12740685.3736249.01609788.1595565.01049553.3375341-.0090192.5090254-.00674888.0593077-.01325791.1020883-.01698742.1224696-.04189161.228932.13269563.4403386.36541902.4424835.21585671.0019894.38528595.0046546.82216479.0123538.09483476.0016698.09483476.0016698.18993053.0033129 1.16876447.0200186 1.75308289.0147904 2.17807912-.0385723.45429894-.0572869.92650915-.6110188 1.32698393-1.2957591.34289141.6108338.81859723 1.2057867 1.2995685 1.2820532.1510118.0244148.3353555.0322555.548787.0275887.1606725-.0035131.3307029-.0140241.5021961-.0293376.1276907-.0114022.2293359-.0228648.29003-.0307451.2258836-.0293282.373669-.251611.3133108-.4712481-.0130351-.0474332-.0339838-.1345011-.0551094-.2441635-.0245945-.1276687-.0423383-.2523857-.0503381-.365988-.0050217-.0713101-.0059948-.1359317-.0027687-.1918983.0059157-.0980798.0077938-.1530073.0108033-.281125.0010795-.0448938.0010795-.0448938.0024606-.0845172.0054208-.1364475.0233824-.2649146.0815132-.544638.0250088-.1201275.1473169-.352189.3398902-.639435.0571394-.0852302.1195783-.1742239.1864664-.26609712.1272143-.17473362.2641361-.35131772.4011075-.52030772.082051-.10123129.145482-.17695689.1808122-.21807676.2967593-.42378347.612817-1.11823437.7291396-1.52536348.1117407-.39153936.202351-1.12501196.254373-1.81690429.029923-.39968605.0410555-.72381216.0410555-1.23011613.0000742-.09758414.0000742-.09758414.0002975-.17670236.0003569-.11115478.0003569-.11115478.000115-.20711835-.0008934-.15683883-.0055282-.31323355-.0207085-.69507578-.0313109-.81293139-.4771727-1.33911388-1.1344906-1.44058831-.559108-.08631314-1.0586051.08188477-1.2779293.31625977-.0755526.08073733.0036753-.2781823-.2159489-.62316278-.1644465-.25841586-.593184-.58905957-.9209287-.65355552-.335487-.06535532-.73539548-.05811715-1.1017193.00667481-.32093157.05742909-.68608434.33741751-.87176225.64688068-.12411885.20686477.03884667-.00592296-.09368743-.23401341-.18231052-.31422641-.60754287-.59486422-1.01411454-.67799709-.34643562-.07139428-.74182572-.04452925-1.09945614.0633873-.43336319.1291117-1.01795827.61460976-.94899189 1.15552627-.34375-.54091651-1.25026717-.691379-1.97906097-.42111797z", fill: "#000" }),
    /* @__PURE__ */ o.jsx("path", { d: "m7.31951013 1.62138197c.20710357.04234751.44724204.20083012.51632974.31990811.08404358.1446387.15562749.36413806.21048667.6366124.02933373.14569467.12179446 1.2125285.29383112 1.32370243.41279229.04533731.41279229.04533731.52658055-.12364345.03545705-.07383858.03545705-.07383858.04226523-.1029106.01416796-.06009544.02463332-.12677987.0351322-.21754028l.00854738-.07915386.00047673-.00942804.00327525-.03167185c.01085148-.11424313.04184125-.4312127.05388392-.53034902.03788792-.31189663.08766449-.52757784.13944093-.6138719.0713024-.11883734.31942298-.28274442.43149612-.30279961.2804398-.04960082.58940103-.05519288.82623993-.00905543.1084394.02134018.3709471.22378689.432331.32024744.1291079.20279957.2524316.84889766.3225486 1.4970065-.0102194.04624251-.0102194.04624251.1640069.28984194.5843296-.06677889.5843296-.06677889.5703629-.17490247.0159511-.03856429.0284824-.08294031.045969-.15118961.0423876-.16089067.0697594-.25204451.111066-.35549917.0288558-.07227096.0592914-.13391873.0904889-.18278042.1209187-.19031132.4335712-.319392.7077174-.27707028.2943447.04543991.4816904.26653537.4994912.72869815.0148821.37434892.0193146.5239164.0201469.6700184l-.0004247.37954865c0 .48831141-.0104951.79388164-.0389535 1.17400348-.0480918.63962116-.1348512 1.34192123-.227649 1.66708484-.0946325.33121345-.3766371.95084197-.6003915 1.27298482-.0161892.01580846-.0841508.09694273-.1710333.20413492-.1445842.17838247-.2892181.36491271-.4247891.5511244-.0723398.09936149-.1402862.19620479-.2030964.2898938-.2440054.36396314-.400553.66098894-.4512157.90434304-.0659304.3172546-.0893838.4850003-.0966379.6675968-.0017072.0490782-.0017072.0490782-.002845.096677-.0028064.119476-.004437.1671639-.0097087.2545848-.0052654.091322-.0038193.187354.00332.2887353.0103318.1467182.1058713.3478531.1058713.3478531s-.2321503-.0119819-.3742084-.0088758c-.1718098.0037567-.3147843-.0023244-.4138162-.0183342-.1440353-.0228411-.53014068-.5057331-.7278511-.8821737-.30227042-.5764228-1.03604858-.5484427-1.33684295-.0394061-.26854779.4591613-.65918083.9172326-.7740684.9317199-.37404082.0469647-.94643778.0520862-2.07160079.0328144-.09480875-.0016381-.46003446-.0128683-.64600494-.0157445-.18597048-.0028763.05008807-.1790283.02786486-.399297-.03726222-.36933-.15125405-.6704984-.38877094-.8705429-.12241569-.1043631-.26774964-.2393104-.56509654-.5215613-.33323493-.3163366-.44236499-.4185353-.57290215-.533275l-.80130455-.89071892c-.03955779-.05174211-.45812831-.5051399-.5872217-.6688539-.28069963-.35597842-.47062947-.71959073-.56844755-1.14820437-.18921973-.83150113-.1793328-1.21146622-.00855589-1.49112273.13743587-.2257023.43815377-.4195862.60596039-.45241793.17165981-.03465512.55153059-.01648617.62179422.02229321.09902279.05401056.13357243.07300285.16379074.09097645.03572494.02124891.05965747.03799198.08182912.05708809.03426437.02951139.07235014.07170412.12420211.14044502.03611591.04821025.07806642.1053997.1423779.19304882.06054643.0816627.09183576.12069421.13369221.1590035.28038907.25662728.68391532.03238058.65052057-.32606956-.00567036-.06086415-.02203766-.12694598-.05458621-.23708502-.04356824-.15021272.00433013-.05284275-.26002629-.56642281-.08720664-.16942124-.13955864-.28835362-.17428227-.4046158l-.03412852-.10219113c-.03838756-.11059767-.09558223-.26854489-.12612861-.35199347l-.02009957-.05467087.002.008-.05974804-.17751191c-.09232236-.28807194-.13413567-.51358087-.12645475-.72681781.01040781-.28751553.16037753-.54506871.58790983-.70400047.40142488-.1488616 1.07786076.00117106 1.20581167.27856864.04319814.09369738.08927466.21199471.13900415.35457792l.03930997.11680217c.05539717.16759437.13470873.41493582.13860471.42816881.02724222.08344874.0471839.13860719.06943813.18441246.00217869.06301886.00217869.06301886.35429398.23177937.41699479-.29154152.41699479-.29154152.38019201-.37525838.00571063-.08773482.00758408-.17356287.00965287-.37317647.00242546-.23402898.00423842-.33154773.00994479-.45966208.01316411-.29554918.0437926-.51142116.09291227-.63864415.09160418-.23801371.25279279-.40993649.4432431-.46667832.24458613-.07380253.51465245-.09215236.73323569-.04710649zm1.21356228 4.27672201c-.20710459.00095412-.37422255.16961903-.37326843.37672361l.016 3.473c.00095412.20710459.16961903.37422251.37672361.37326841.20710459-.0009541.37422255-.16961901.37326843-.37672359l-.016-3.473c-.00095412-.20710459-.16961903-.37422255-.37672361-.37326843zm2.03332759.00229602c-.2071068 0-.375.16789322-.375.375v3.459c0 .20710678.1678932.375.375.375s.375-.16789322.375-.375v-3.459c0-.20710678-.1678932-.375-.375-.375zm-4.01399856.02930704c-.20710289.00126946-.37396385.17018863-.3726944.37729152l.021 3.426c.00126946.20710289.17018863.37396384.37729152.37269444.20710289-.0012695.37396385-.17018867.3726944-.37729156l-.021-3.426c-.00126946-.20710289-.17018863-.37396385-.37729152-.3726944z", fill: "#fff" })
  ] }) });
}
function d0() {
  return /* @__PURE__ */ o.jsxs("svg", { width: "16", height: "16", viewBox: "0 0 20 20", fill: "none", xmlns: "http://www.w3.org/2000/svg", children: [
    /* @__PURE__ */ o.jsx("circle", { cx: "10", cy: "10", r: "8", stroke: "rgba(0,0,0,0.15)", strokeWidth: "2" }),
    /* @__PURE__ */ o.jsx("path", { d: "M10 2A8 8 0 0 1 18 10", stroke: "black", strokeWidth: "2", strokeLinecap: "round" })
  ] });
}
const fc = "M0-8.4 2.55-3.65H-2.55ZM0 8.4 2.55 3.65H-2.55Z";
function Fi({ turn: u }) {
  return /* @__PURE__ */ o.jsx("svg", { width: "21", height: "21", viewBox: "-14 -14 28 28", overflow: "visible", children: /* @__PURE__ */ o.jsxs("g", { transform: `rotate(${u})`, strokeLinejoin: "round", children: [
    /* @__PURE__ */ o.jsx("path", { d: fc, style: { fill: "var(--ss-cursor-edge, #fff)", stroke: "var(--ss-cursor-edge, #fff)" }, strokeWidth: "3.2" }),
    /* @__PURE__ */ o.jsx("path", { d: fc, style: { fill: "var(--ss-cursor-line, #000)", stroke: "var(--ss-cursor-line, #000)" }, strokeWidth: "1.2" })
  ] }) });
}
const f0 = () => /* @__PURE__ */ o.jsx(Fi, { turn: 0 }), p0 = () => /* @__PURE__ */ o.jsx(Fi, { turn: 90 }), h0 = () => /* @__PURE__ */ o.jsx(Fi, { turn: -45 }), m0 = () => /* @__PURE__ */ o.jsx(Fi, { turn: 45 }), pc = {
  pointer: i0,
  ibeam: s0,
  crosshair: o0,
  hand: u0,
  open: a0,
  grab: c0,
  wait: d0,
  "resize-ns": f0,
  "resize-ew": p0,
  "resize-nwse": h0,
  "resize-nesw": m0
}, v0 = {
  pointer: { x: 7.5, y: 5.25 },
  ibeam: { x: 5, y: 8 },
  crosshair: { x: 8.5, y: 8.5 },
  hand: { x: 9.75, y: 3.25 },
  open: { x: 11.7, y: 10.4 },
  grab: { x: 12, y: 12 },
  wait: { x: 8, y: 8 },
  "resize-ns": { x: 10.5, y: 10.5 },
  "resize-ew": { x: 10.5, y: 10.5 },
  "resize-nwse": { x: 10.5, y: 10.5 },
  "resize-nesw": { x: 10.5, y: 10.5 }
}, y0 = { x: 4, y: 3 };
function g0() {
  return /* @__PURE__ */ o.jsx("svg", { width: "22", height: "22", viewBox: "0 0 22 22", className: "ss-cursor__arrow", "aria-hidden": !0, children: /* @__PURE__ */ o.jsx("path", { d: "M4 3 18.5 9.6 11.8 11.8 9.6 18.5Z" }) });
}
function w0({ cursorRef: u, style: m = "real", kind: a }) {
  return /* @__PURE__ */ o.jsxs("div", { ref: u, className: "ss-cursor", "data-style": m, "data-kind": a, "aria-hidden": !0, children: [
    m === "touch" && /* @__PURE__ */ o.jsx("span", { className: "ss-cursor__streak" }),
    /* @__PURE__ */ o.jsxs("div", { className: "ss-cursor__press", children: [
      (m === "circle" || m === "touch") && /* @__PURE__ */ o.jsx("span", { className: "ss-cursor__dot" }),
      m !== "circle" && m !== "touch" && Object.keys(pc).map((x) => {
        const S = m === "arrow";
        if (S && x !== "pointer" && x !== "ibeam") return null;
        const j = S && x === "pointer" ? g0 : pc[x], F = S && x === "pointer" ? y0 : v0[x], G = S && a !== "ibeam" ? "pointer" : a;
        return /* @__PURE__ */ o.jsx(
          "div",
          {
            className: "ss-cursor__glyph",
            "data-glyph": x,
            "data-active": x === G,
            style: { marginLeft: -F.x, marginTop: -F.y, transformOrigin: `${F.x}px ${F.y}px` },
            children: /* @__PURE__ */ o.jsx(j, {})
          },
          x
        );
      })
    ] })
  ] });
}
function x0(u, m) {
  const a = document.createElement("span");
  a.className = "ss-ripple", a.style.left = `${m.x}px`, a.style.top = `${m.y}px`, u.appendChild(a), a.addEventListener("animationend", () => a.remove());
}
const k0 = L.createContext({
  theme: "light",
  palette: "accent",
  fidelity: "standard",
  layout: "wide"
}), rr = {
  now: () => performance.now(),
  raf: (u) => requestAnimationFrame(u),
  cancelRaf: (u) => cancelAnimationFrame(u),
  // Layout must finish even when a preview is paused. Keep these callbacks
  // separate: running arbitrary motion RAFs at a frozen timestamp can still
  // advance a spring that integrates once per callback.
  layoutRaf: (u) => {
    var m;
    return ((m = rr.recording) == null ? void 0 : m.requestLayoutFrame(u)) ?? requestAnimationFrame(u);
  },
  cancelLayoutRaf: (u) => {
    const m = rr.recording;
    m ? m.cancelLayoutFrame(u) : cancelAnimationFrame(u);
  },
  timeout: (u, m) => window.setTimeout(u, m),
  clearTimeout: (u) => window.clearTimeout(u),
  /** The recorder's control while one drives the page, else null. */
  get recording() {
    var u;
    return typeof window > "u" ? null : ((u = window.__stageshow) == null ? void 0 : u.clock) ?? null;
  }
}, S0 = {};
function j0({
  width: u,
  height: m,
  initial: a = S0,
  script: x,
  poster: S,
  cursor: j,
  hover: F,
  play: G = "loop",
  compact: A,
  keys: Y = "bottom",
  palette: T = "accent",
  greys: J,
  fidelity: b = "standard",
  specimen: se,
  unframed: V,
  speed: X = 1,
  accent: B,
  tokens: fe,
  ground: we,
  fill: _e = !1,
  theme: ee = "light",
  className: he,
  children: ge
}) {
  const D = G === "hover" && typeof window < "u" && window.matchMedia("(hover: none)").matches ? "once" : G, [C, ce] = L.useState("wide"), Z = L.useRef(C);
  Z.current = C;
  const pe = () => {
    const O = j.at;
    return typeof O == "object" && "wide" in O ? O[Z.current] : O;
  }, [ze, Ee] = L.useState(!1), ke = C === "compact" && A ? A.width : u, Te = C === "compact" && A ? A.height : m, Re = L.useRef(null), ue = L.useRef(null), P = L.useRef(null), H = Oi(), M = !x || H, [c, p] = L.useState(() => M && S ? S : a), y = L.useRef(c);
  y.current = c;
  const [k, E] = L.useState(1), I = L.useRef(1);
  I.current = k;
  const K = typeof window > "u" ? {} : window.__stageshow ?? {}, re = X / (K.slow ?? 1), te = K.theme ?? ee, [ne, de] = L.useState((j == null ? void 0 : j.kind) ?? "pointer"), ye = (O) => {
    const me = ue.current;
    !me || H || x0(me, O);
  }, Me = L.useRef(ne);
  Me.current = ne;
  const [Ge, Ce] = L.useState({ id: 0, caps: [], show: !1, down: !1 }), [ln, Oe] = L.useState(null), tt = L.useRef(Ge);
  tt.current = Ge;
  const Fe = L.useRef({ x: 0, y: 0 }), xe = L.useRef(null), [pt, Et] = L.useState(0), It = L.useRef(!1), Dt = L.useRef(!1), sn = L.useRef(null);
  L.useLayoutEffect(() => {
    const O = Re.current;
    if (!O) return;
    const me = () => {
      var Zt, kn;
      const Ae = O.clientWidth, rt = !!((Zt = O.parentElement) != null && Zt.closest("[data-ss-wide]")), Nt = A && !rt && Ae < A.below ? "compact" : "wide";
      ce(Nt);
      const ct = _e || !!((kn = O.parentElement) != null && kn.closest("[data-ss-fill]"));
      Ee(ct);
      const Se = Nt === "compact" ? A.width : u, Ze = Math.min(ct ? 2 : 1, Ae / Se);
      E(Ze), Et(Math.max(0, (Ae - Se * Ze) / 2));
    };
    me();
    const ae = new ResizeObserver(me);
    ae.observe(O);
    const qe = new MutationObserver(me);
    for (let Ae = O.parentElement; Ae; Ae = Ae.parentElement)
      qe.observe(Ae, { attributes: !0, attributeFilter: ["data-ss-wide", "data-ss-fill"] });
    return () => {
      ae.disconnect(), qe.disconnect();
    };
  }, [u, A == null ? void 0 : A.below, A == null ? void 0 : A.width, _e]);
  const [ht, on] = L.useState({}), Gt = L.useCallback(() => {
    const O = ue.current;
    if (!O) return {};
    const me = {}, ae = O.querySelectorAll("[data-target]");
    if (!ae.length) return me;
    const qe = _o(O, I.current);
    return ae.forEach((Ae) => {
      me[Ae.dataset.target] = Zf(O, Ae, I.current, qe);
    }), me;
  }, []), xn = L.useRef({ n: 0, frame: 0, owed: !1 }), nt = L.useCallback(() => {
    const O = xn.current;
    if (O.frame || (O.frame = rr.layoutRaf(() => {
      if (O.n = 0, O.frame = 0, !O.owed) return;
      O.owed = !1;
      const ae = Gt();
      on((qe) => cc(qe, ae) ? qe : ae);
    })), O.n >= 4) {
      O.owed = !0;
      return;
    }
    O.n++;
    const me = Gt();
    on((ae) => cc(ae, me) ? ae : me);
  }, [Gt]);
  L.useLayoutEffect(nt), L.useLayoutEffect(() => () => {
    rr.cancelLayoutRaf(xn.current.frame), xn.current = { n: 0, frame: 0, owed: !1 };
  }, []), L.useEffect(() => {
    const O = ue.current;
    if (O)
      return O.addEventListener("transitionend", nt), O.addEventListener("animationend", nt), () => {
        O.removeEventListener("transitionend", nt), O.removeEventListener("animationend", nt);
      };
  }, [nt]);
  const Yt = L.useCallback((O) => ht[O] ?? kc, [ht]), [Ii, Ar] = L.useState(!0);
  L.useLayoutEffect(() => {
    Ar(!0);
    let O = !0, me = 0;
    const ae = () => {
      me = rr.layoutRaf(() => {
        me = rr.layoutRaf(() => O && Ar(!1));
      });
    };
    return !document.fonts || document.fonts.status === "loaded" ? ae() : document.fonts.ready.then(() => O && ae()), () => {
      O = !1, rr.cancelLayoutRaf(me);
    };
  }, [C]);
  const un = L.useRef(0), Wn = L.useRef(0), an = L.useRef(!1), cn = L.useRef(null), Xt = L.useCallback((O) => {
    Wn.current && !an.current && Math.hypot(O.x - Fe.current.x, O.y - Fe.current.y) > 0.5 && (an.current = !0, cn.current ?? (cn.current = performance.now() - Wn.current)), Fe.current = O, un.current = performance.now();
    const me = P.current;
    me && (me.style.transform = `translate(${O.x}px, ${O.y}px)`, me.removeAttribute("data-idle"));
  }, []), $t = L.useCallback((O) => {
    typeof O == "object" && O !== null && "wide" in O && (O = Z.current === "compact" ? O.compact : O.wide);
    const me = Sc(O);
    if (me === null) return O;
    const ae = ue.current, qe = ae == null ? void 0 : ae.querySelector(`[data-target="${me}"]`);
    if (!ae || !qe)
      return Mr(`no element with data-target="${me}"`), Fe.current;
    const Ae = xl(ae, qe, I.current), rt = typeof O == "string" ? { x: 0.5, y: 0.5 } : { x: O.x ?? 0.5, y: O.y ?? 0.5 };
    return { x: Ae.x + Ae.width * rt.x, y: Ae.y + Ae.height * rt.y };
  }, []);
  L.useLayoutEffect(() => {
    if (!M || !F) return;
    const O = ue.current;
    F.forEach((me) => {
      var ae;
      return (ae = O == null ? void 0 : O.querySelector(`[data-target="${me}"]`)) == null ? void 0 : ae.setAttribute("data-hover", "");
    });
  }), L.useLayoutEffect(() => {
    j && !Wn.current && Xt($t(pe()));
  }, [k, C]);
  const Hn = L.useRef(0), mt = L.useRef(0), qt = L.useCallback(() => {
    var O;
    ++Hn.current, cancelAnimationFrame(mt.current), mt.current = 0, (O = ue.current) == null || O.removeAttribute("data-settling");
  }, []), lr = L.useCallback((O = !1) => {
    var qe, Ae, rt, Nt, ct;
    qt();
    const me = Hn.current;
    if (Dt.current = !1, p(a), de((j == null ? void 0 : j.kind) ?? "pointer"), Ce((Se) => ({ ...Se, show: !1, down: !1 })), Oe(null), (qe = ue.current) == null || qe.querySelectorAll("[data-hover],[data-pressed]").forEach((Se) => {
      Se.removeAttribute("data-hover"), Se.removeAttribute("data-pressed");
    }), (Ae = ue.current) == null || Ae.removeAttribute("data-mark"), (rt = ue.current) == null || rt.querySelectorAll("[data-scrolled]").forEach((Se) => {
      Se.scrollTop = 0, Se.removeAttribute("data-scrolled"), jc(Se);
    }), (Nt = ue.current) == null || Nt.querySelectorAll("[data-scrolling]").forEach((Se) => Se.removeAttribute("data-scrolling")), (ct = P.current) == null || ct.removeAttribute("data-pressed"), sn.current = null, !j) return;
    if (!O) {
      mt.current = requestAnimationFrame(() => {
        var Se;
        mt.current = 0, Xt($t(pe())), (Se = xe.current) == null || Se.call(xe, Fe.current);
      });
      return;
    }
    const ae = ue.current;
    ae == null || ae.setAttribute("data-settling", ""), mt.current = requestAnimationFrame(() => {
      const Se = { ...Fe.current }, Ze = $t(pe()), Zt = Pr(320 + Math.hypot(Ze.x - Se.x, Ze.y - Se.y) * 0.7, 380, 700), kn = performance.now(), Sn = () => {
        if (Hn.current !== me) return;
        const ir = Math.min(1, (performance.now() - kn) / Zt), vt = Mi(ir);
        Xt({ x: Se.x + (Ze.x - Se.x) * vt, y: Se.y + (Ze.y - Se.y) * vt }), ir < 1 ? mt.current = requestAnimationFrame(Sn) : (mt.current = 0, ae == null || ae.removeAttribute("data-settling"));
      };
      Sn();
    });
  }, [C]), Or = L.useMemo(
    () => (O) => r0(O, {
      rootRef: ue,
      cursorRef: P,
      pos: Fe,
      hovered: sn,
      kindRef: Me,
      keysRef: tt,
      dragging: Dt,
      autoUsed: It,
      autoRef: xe,
      scaleRef: I,
      speed: re,
      layout: C,
      cursor: j,
      resolve: $t,
      place: Xt,
      remeasure: nt,
      ripple: ye,
      setState: p,
      setKind: de,
      setKeys: Ce,
      setLastKeys: Oe
    }),
    [$t, Xt, re, C]
    // eslint-disable-line react-hooks/exhaustive-deps
  );
  L.useEffect(() => {
    const O = ue.current;
    if (M || !x)
      return lr(), O.removeAttribute("data-offscreen"), p(S ?? a), qt;
    lr();
    const me = Re.current;
    let ae = null, qe = !1, Ae = !1, rt = !1;
    const Nt = (j == null ? void 0 : j.idle) ?? 4e3, ct = 1200;
    let Se = 0, Ze = 0;
    const Zt = () => {
      window.clearInterval(Se), !(!j || Nt === !1) && (un.current = performance.now(), Se = window.setInterval(() => {
        var dn;
        const Le = P.current;
        if (!Le) return;
        const yt = performance.now();
        if (!an.current) {
          cn.current === null && yt - un.current > ct && Le.setAttribute("data-idle", "");
          return;
        }
        Le.hasAttribute("data-pressed") || (dn = ue.current) != null && dn.querySelector("[data-hover]") ? un.current = yt : yt - un.current > Nt && Le.setAttribute("data-idle", "");
      }, 150));
    }, kn = () => {
      Wn.current = performance.now(), an.current = !1, window.clearTimeout(Ze);
      const Le = P.current, yt = cn.current;
      Nt === !1 || !Le || yt === null || yt <= ct || (Le.setAttribute("data-idle", ""), Ze = window.setTimeout(() => Le.removeAttribute("data-idle"), yt - 400));
    }, Sn = () => {
      var Le;
      window.clearInterval(Se), window.clearTimeout(Ze), Wn.current = 0, (Le = P.current) == null || Le.removeAttribute("data-idle");
    }, ir = () => {
      window.clearInterval(Se), window.clearTimeout(Ze);
      const Le = P.current, yt = () => (Le == null ? void 0 : Le.hasAttribute("data-pressed")) || O.querySelector("[data-hover]");
      if (!j || Nt === !1 || !Le || Le.hasAttribute("data-idle") || yt()) return;
      const dn = (an.current ? Nt : ct) - (performance.now() - un.current);
      Ze = window.setTimeout(() => {
        yt() || Le.setAttribute("data-idle", "");
      }, Math.max(0, dn));
    }, vt = () => {
      if (ae || rt || !qe || document.hidden || D === "hover" && !Ae) return;
      qt(), j && Xt($t(pe())), ae = new AbortController();
      const Le = ae.signal;
      Zt();
      const yt = Or(Le);
      (async () => {
        do {
          kn();
          try {
            await x(yt);
          } catch (dn) {
            if (dn instanceof Tr) return;
            console.error("[stageshow] script error", dn), ae = null, Sn();
            return;
          }
          D === "loop" && Ec() && l0(y.current, a, Fe.current, j ? $t(pe()) : null);
        } while (D === "loop" && !Le.aborted);
        D === "once" && !Le.aborted && (rt = !0, ir());
      })();
    }, sr = (Le = !1) => {
      Sn(), ae && (ae.abort(), ae = null, rt || lr(Le));
    }, or = () => O.toggleAttribute("data-offscreen", !qe || document.hidden);
    or();
    const jl = new IntersectionObserver(([Le]) => {
      qe = Le.isIntersecting, or(), qe ? vt() : sr();
    });
    jl.observe(me);
    const Fr = () => {
      or(), document.hidden ? sr() : vt();
    };
    document.addEventListener("visibilitychange", Fr);
    const Ir = () => {
      Ae = !0, vt();
    }, Dr = () => {
      Ae = !1, sr(!0);
    };
    return D === "hover" && (me.addEventListener("pointerenter", Ir), me.addEventListener("pointerleave", Dr)), () => {
      jl.disconnect(), document.removeEventListener("visibilitychange", Fr), me.removeEventListener("pointerenter", Ir), me.removeEventListener("pointerleave", Dr), Sn(), ae == null || ae.abort(), ae = null, xe.current = null, qt();
    };
  }, [M, x, Or, D, C]), L.useLayoutEffect(() => {
    var O;
    j && !M && !Dt.current && ((O = xe.current) == null || O.call(xe, Fe.current));
  }, [c]);
  const kl = L.useMemo(() => ({ theme: te, palette: T, fidelity: b, layout: C }), [te, T, b, C]), Sl = j && (!x || !M || j.still);
  return /* @__PURE__ */ o.jsx("div", { ref: Re, className: `ss-fit${he ? ` ${he}` : ""}`, style: { maxWidth: ze ? void 0 : u, height: Te * k }, children: /* @__PURE__ */ o.jsxs(
    "div",
    {
      ref: ue,
      className: "ss-stage",
      "data-specimen": se || void 0,
      "data-unframed": V || void 0,
      "data-still": M || void 0,
      "data-placing": Ii || void 0,
      "data-theme": te,
      "data-palette": T,
      "data-greys": J === "cool" ? "cool" : void 0,
      "data-fidelity": b,
      "data-layout": C,
      style: {
        width: ke,
        height: Te,
        marginLeft: pt || void 0,
        transform: `scale(${k})`,
        ...fe,
        ...B ? { "--ss-accent": B, "--ss-accent-2": B, "--ss-accent-soft": `color-mix(in srgb, ${B} 14%, transparent)` } : null
      },
      children: [
        we && /* @__PURE__ */ o.jsx(
          "div",
          {
            className: "ss-ground",
            "aria-hidden": !0,
            style: Array.isArray(we) ? { "--ss-orb-1": we[0], "--ss-orb-2": we[1], ...we[2] ? { "--ss-orb-3": we[2] } : null } : void 0
          }
        ),
        /* @__PURE__ */ o.jsx(xc.Provider, { value: M, children: /* @__PURE__ */ o.jsx(k0.Provider, { value: kl, children: ge(c, Yt, C) }) }),
        x && /* @__PURE__ */ o.jsx(Yf, { rows: [ln, Ge], at: typeof Y == "string" ? Y : Y[C] }),
        Sl && /* @__PURE__ */ o.jsx(w0, { cursorRef: P, style: j.style, kind: ne })
      ]
    }
  ) });
}
function wl() {
  return /* @__PURE__ */ o.jsxs("span", { className: "ss-window__lights", children: [
    /* @__PURE__ */ o.jsx("span", { className: "ss-window__dot" }),
    /* @__PURE__ */ o.jsx("span", { className: "ss-window__dot" }),
    /* @__PURE__ */ o.jsx("span", { className: "ss-window__dot" })
  ] });
}
function E0() {
  return /* @__PURE__ */ o.jsxs("svg", { className: "ss-window__lock", width: "7", height: "8", viewBox: "0 0 7 8", "aria-hidden": !0, children: [
    /* @__PURE__ */ o.jsx("path", { d: "M1.5 3.3V2.4a2 2 0 0 1 4 0v.9", fill: "none", stroke: "currentColor", strokeWidth: "1.1" }),
    /* @__PURE__ */ o.jsx("rect", { x: "0", y: "3.3", width: "7", height: "4.7", rx: "1.2", fill: "currentColor" })
  ] });
}
function hc({ back: u }) {
  return /* @__PURE__ */ o.jsx("svg", { className: "ss-window__chev", width: "10", height: "10", viewBox: "0 0 10 10", "aria-hidden": !0, children: /* @__PURE__ */ o.jsx("path", { d: u ? "M6.5 1.5 3 5l3.5 3.5" : "M3.5 1.5 7 5 3.5 8.5", fill: "none", stroke: "currentColor", strokeWidth: "1.4", strokeLinecap: "round", strokeLinejoin: "round" }) });
}
function Nc({ url: u, urlShape: m, tabs: a, nav: x, title: S, sidebar: j, sidebarWidth: F = 180, sidebarStyle: G, toolbar: A, lead: Y, body: T, className: J, receded: b, chrome: se, lights: V, lightsSize: X, barSize: B, children: fe, ...we }) {
  const _e = `ss-window ss-recede${J ? ` ${J}` : ""}`, ee = X === "large" ? "large" : void 0, he = B === "tall" ? "tall" : void 0;
  if (se === "terminal")
    return /* @__PURE__ */ o.jsxs("div", { ...we, className: _e, "data-chrome": "terminal", "data-lights": V === "grey" ? "grey" : void 0, "data-lights-size": ee, "data-receded": b || void 0, children: [
      /* @__PURE__ */ o.jsxs("div", { className: "ss-window__bar", children: [
        /* @__PURE__ */ o.jsx(wl, {}),
        S !== void 0 && /* @__PURE__ */ o.jsx("span", { className: "ss-term__title", children: S })
      ] }),
      /* @__PURE__ */ o.jsx("div", { ...T, className: `ss-window__body ss-term${T != null && T.className ? ` ${T.className}` : ""}`, children: fe })
    ] });
  if (se === "glass" || se === "card" || se === "hairline")
    return /* @__PURE__ */ o.jsxs("div", { ...we, className: _e, "data-chrome": se, "data-lights": V === "color" || V === "white" ? V : se === "glass" ? "grey" : void 0, "data-receded": b || void 0, children: [
      /* @__PURE__ */ o.jsxs("div", { className: "ss-window__bar", children: [
        /* @__PURE__ */ o.jsx(wl, {}),
        u !== void 0 && /* @__PURE__ */ o.jsxs("span", { className: "ss-window__url", children: [
          se === "glass" && /* @__PURE__ */ o.jsx(E0, {}),
          /* @__PURE__ */ o.jsx("span", { className: "ss-window__url-text", children: u })
        ] }),
        /* @__PURE__ */ o.jsx("span", { className: "ss-window__end", children: A })
      ] }),
      /* @__PURE__ */ o.jsx("div", { ...T, className: `ss-window__body${T != null && T.className ? ` ${T.className}` : ""}`, children: fe })
    ] });
  const ge = u !== void 0 && /* @__PURE__ */ o.jsxs(o.Fragment, { children: [
    x && /* @__PURE__ */ o.jsxs("span", { className: "ss-window__nav", children: [
      /* @__PURE__ */ o.jsx(hc, { back: !0 }),
      /* @__PURE__ */ o.jsx(hc, {})
    ] }),
    /* @__PURE__ */ o.jsx("span", { className: "ss-window__url", children: u })
  ] });
  return j !== void 0 ? /* @__PURE__ */ o.jsxs("div", { ...we, className: _e, "data-kind": "sidebar", "data-side": G === "floating" ? "floating" : void 0, "data-lights": V === "grey" ? "grey" : void 0, "data-lights-size": ee, "data-bar": he, "data-receded": b || void 0, "data-url-shape": m, children: [
    /* @__PURE__ */ o.jsxs("aside", { className: "ss-window__side", style: { width: F }, children: [
      /* @__PURE__ */ o.jsx("div", { className: "ss-window__side-top", children: /* @__PURE__ */ o.jsx(wl, {}) }),
      j
    ] }),
    /* @__PURE__ */ o.jsxs("div", { className: "ss-window__main", children: [
      /* @__PURE__ */ o.jsxs("div", { className: "ss-window__bar", children: [
        S !== void 0 && /* @__PURE__ */ o.jsx("span", { className: "ss-window__heading", children: S }),
        Y,
        ge,
        /* @__PURE__ */ o.jsx("span", { className: "ss-window__spacer" }),
        A
      ] }),
      /* @__PURE__ */ o.jsx("div", { ...T, className: `ss-window__body${T != null && T.className ? ` ${T.className}` : ""}`, children: fe })
    ] })
  ] }) : a != null && a.length ? /* @__PURE__ */ o.jsxs("div", { ...we, className: _e, "data-kind": "tabs", "data-lights": V === "grey" ? "grey" : void 0, "data-lights-size": ee, "data-receded": b || void 0, "data-url-shape": m, children: [
    /* @__PURE__ */ o.jsxs("div", { className: "ss-window__tabs", children: [
      /* @__PURE__ */ o.jsx(wl, {}),
      a.map((D, C) => /* @__PURE__ */ o.jsxs("span", { className: "ss-window__tab", "data-active": C === 0 || void 0, children: [
        /* @__PURE__ */ o.jsx("span", { className: "ss-window__favicon" }),
        /* @__PURE__ */ o.jsx("span", { className: "ss-window__tab-label", children: D })
      ] }, C))
    ] }),
    /* @__PURE__ */ o.jsxs("div", { className: "ss-window__bar", children: [
      ge,
      A
    ] }),
    /* @__PURE__ */ o.jsx("div", { ...T, className: `ss-window__body${T != null && T.className ? ` ${T.className}` : ""}`, children: fe })
  ] }) : /* @__PURE__ */ o.jsxs("div", { ...we, className: _e, "data-receded": b || void 0, "data-url-shape": m, "data-lights": V === "grey" ? "grey" : void 0, "data-lights-size": ee, "data-bar": he, children: [
    /* @__PURE__ */ o.jsxs("div", { className: "ss-window__bar", children: [
      /* @__PURE__ */ o.jsx(wl, {}),
      ge,
      S !== void 0 && /* @__PURE__ */ o.jsx("span", { className: "ss-window__title", "data-toolbar": A ? !0 : void 0, children: S }),
      Y,
      u === void 0 && S === void 0 && /* @__PURE__ */ o.jsx("span", { className: "ss-window__spacer" }),
      A
    ] }),
    /* @__PURE__ */ o.jsx("div", { ...T, className: `ss-window__body${T != null && T.className ? ` ${T.className}` : ""}`, children: fe })
  ] });
}
const N0 = ["var(--ss-ink-1)", "var(--ss-ink-2)", "var(--ss-ink-3)", "var(--ss-ink-4)", "var(--ss-ink-5)"];
function Bn({ w: u, h: m = 6, tone: a = 3, r: x = 2, shrink: S, className: j, style: F, ...G }) {
  const A = S ?? (typeof u == "number" && u > m * 3);
  return /* @__PURE__ */ o.jsx("span", { ...G, className: `ss-bar${j ? ` ${j}` : ""}`, "data-shrink": A || void 0, style: { width: u, height: m, borderRadius: x, background: N0[a - 1], ...F } });
}
const rn = [
  {
    id: "TC-001",
    pri: "P0",
    cat: "Smoke",
    title: "Load the staging URL and verify the shell",
    status: "PASS",
    locator: "none: —",
    actual: "Loaded the page shell"
  },
  {
    id: "TC-002",
    pri: "P0",
    cat: "Accessibility",
    title: "Check accessible names and the H1",
    status: "FAIL",
    locator: "none: —",
    actual: "AssertionError: no H1 element"
  },
  {
    id: "TC-003",
    pri: "P1",
    cat: "Validation",
    title: "Submit the login form empty",
    status: "FAIL",
    locator: "test_id: login-button",
    actual: "TargetNotFound: login-button"
  },
  {
    id: "TC-004",
    pri: "P3",
    cat: "Responsive",
    title: "Re-check the page at 390×844",
    status: "PASS",
    locator: "none: —",
    actual: "No horizontal overflow"
  }
], _0 = ["crawl", "recall", "plan", "execute", "heal", "report"], mc = [0, 1120, 2240, 3360, 4471], _c = {
  visible: 4,
  done: 4,
  running: !1,
  completed: !0,
  selected: "TC-002",
  artifacts: !0,
  tab: 0,
  phase: 6,
  tokens: 4471
}, C0 = _c;
async function z0(u) {
  await u.wait(1200), await u.move("run"), await u.wait(300), await u.click(), await u.set({ visible: 0, done: 0, running: !0, completed: !1, selected: null, artifacts: !1, tab: 0, phase: 0, tokens: 0 }), await u.wait(450);
  for (const m of [1, 2, 3, 4])
    await u.set({ phase: m }), await u.wait(m === 1 ? 720 : 520);
  for (let m = 1; m <= rn.length; m++)
    await u.set({ visible: m }), await u.wait(460), await u.set({ done: m, tokens: mc[m] }), await u.wait(260);
  await u.set({ phase: 5 }), await u.wait(360), await u.set({ phase: 6, running: !1, completed: !0, artifacts: !0, tokens: mc[4] }), await u.wait(760), await u.move("case-tc002"), await u.wait(320), await u.click(), await u.set({ selected: "TC-002" }), await u.wait(1100), await u.move("rest"), await u.wait(2500);
}
function R0() {
  return /* @__PURE__ */ o.jsx(
    j0,
    {
      width: 900,
      height: 600,
      compact: { below: 620, width: 358, height: 280 },
      theme: "dark",
      initial: _c,
      poster: C0,
      script: z0,
      cursor: {
        at: {
          wide: { at: "rest", x: 0.64, y: 0.52 },
          compact: { at: "rest", x: 0.5, y: 0.5 }
        },
        style: "arrow",
        ripple: !0,
        idle: !1
      },
      className: "zq",
      tokens: {
        "--ss-font": '"Geist", ui-sans-serif, system-ui, sans-serif',
        "--ss-mono": '"Geist Mono", ui-monospace, SFMono-Regular, monospace',
        "--ss-accent": "#E4F87A",
        "--ss-accent-soft": "rgba(228, 248, 122, 0.14)",
        "--ss-canvas": "#0A0A0A",
        "--ss-surface": "#141414",
        "--ss-chrome": "#0F0F0F",
        "--ss-raised": "#1B1B1B",
        "--ss-line": "#2A2A2A",
        "--ss-line-faint": "#222222",
        "--ss-text": "#8A8A85",
        "--ss-text-strong": "#F2F2ED",
        "--ss-text-faint": "#5F5F5A",
        "--ss-ink-1": "rgba(255,255,255,0.045)",
        "--ss-ink-2": "rgba(255,255,255,0.075)",
        "--ss-ink-3": "rgba(255,255,255,0.115)",
        "--ss-ink-4": "rgba(255,255,255,0.2)",
        "--ss-ink-5": "rgba(255,255,255,0.32)"
      },
      children: (u, m, a) => a === "compact" ? /* @__PURE__ */ o.jsx(T0, { s: u }) : /* @__PURE__ */ o.jsx(P0, { s: u })
    }
  );
}
function Co(u) {
  return rn.slice(0, u.visible);
}
function Cc(u) {
  const m = rn.slice(0, u.done);
  return {
    pass: m.filter((a) => a.status === "PASS").length,
    fail: m.filter((a) => a.status === "FAIL").length,
    blocked: m.filter((a) => a.status === "BLOCKED").length
  };
}
function zc(u, m) {
  return m < u.done ? rn[m].status : "RUNNING";
}
function L0(u, m) {
  return u.completed || u.phase > m + 1 ? "done" : u.phase === m + 1 ? "active" : "idle";
}
function Rc({ s: u }) {
  return /* @__PURE__ */ o.jsx(
    Ti,
    {
      variant: "primary",
      size: "small",
      icon: u.running ? /* @__PURE__ */ o.jsx(Rf, { size: 10 }) : /* @__PURE__ */ o.jsx(Df, { size: 10 }),
      "data-target": "run",
      className: "zq-run",
      "data-running": u.running || void 0,
      children: u.running ? "Running…" : "Run audit"
    }
  );
}
function P0({ s: u }) {
  const m = Cc(u), a = rn.find((x) => x.id === u.selected) || null;
  return /* @__PURE__ */ o.jsx(
    Nc,
    {
      url: /* @__PURE__ */ o.jsxs("span", { className: "zq-address", children: [
        /* @__PURE__ */ o.jsx(wc, { size: 11 }),
        "zentriq.duckdns.org/app"
      ] }),
      sidebar: /* @__PURE__ */ o.jsx(M0, {}),
      sidebarWidth: 208,
      toolbar: /* @__PURE__ */ o.jsx(Rc, { s: u }),
      className: "zq-win",
      body: { className: "zq-body" },
      children: /* @__PURE__ */ o.jsxs("div", { className: "zq-main", children: [
        /* @__PURE__ */ o.jsxs("header", { className: "zq-head", children: [
          /* @__PURE__ */ o.jsxs("div", { children: [
            /* @__PURE__ */ o.jsx("div", { className: "zq-eyebrow", children: "Workspace" }),
            /* @__PURE__ */ o.jsx("h1", { className: "zq-title", children: "Results" })
          ] }),
          /* @__PURE__ */ o.jsxs("div", { className: "zq-head-right", children: [
            /* @__PURE__ */ o.jsx(Ai, { tone: u.completed ? "success" : "accent", dot: !0, children: u.completed ? "COMPLETED" : "RUNNING" }),
            /* @__PURE__ */ o.jsx("span", { className: "zq-run-id", children: "RUN 3C44DD08" })
          ] })
        ] }),
        /* @__PURE__ */ o.jsx(A0, { s: u }),
        /* @__PURE__ */ o.jsxs("div", { className: "zq-summary", children: [
          /* @__PURE__ */ o.jsxs("div", { className: "zq-target", children: [
            /* @__PURE__ */ o.jsx("span", { className: "zq-label", children: "TARGET" }),
            /* @__PURE__ */ o.jsx("span", { className: "zq-target-url", children: "zentriq.duckdns.org/terms" })
          ] }),
          /* @__PURE__ */ o.jsx(Lr, { label: "CASES", value: String(Co(u).length) }),
          /* @__PURE__ */ o.jsx(Lr, { label: "PASS", value: String(m.pass), tone: "pass" }),
          /* @__PURE__ */ o.jsx(Lr, { label: "FAIL", value: String(m.fail), tone: "fail" }),
          /* @__PURE__ */ o.jsx(Lr, { label: "BLOCKED", value: String(m.blocked) }),
          /* @__PURE__ */ o.jsx(Lr, { label: "TOKENS", value: /* @__PURE__ */ o.jsx(Qf, { value: u.tokens }) }),
          /* @__PURE__ */ o.jsx(Lr, { label: "COST", value: "$0.0010" })
        ] }),
        /* @__PURE__ */ o.jsxs("div", { className: "zq-grid", children: [
          /* @__PURE__ */ o.jsx(O0, { s: u }),
          /* @__PURE__ */ o.jsx(F0, { s: u, selected: a })
        ] }),
        /* @__PURE__ */ o.jsx("span", { className: "zq-rest", "data-target": "rest" })
      ] })
    }
  );
}
function T0({ s: u }) {
  const m = Cc(u), a = rn.find((S) => S.id === u.selected) || null, x = a || rn[1];
  return /* @__PURE__ */ o.jsx(
    Nc,
    {
      url: /* @__PURE__ */ o.jsxs("span", { className: "zq-address", children: [
        /* @__PURE__ */ o.jsx(wc, { size: 10 }),
        "zentriq.duckdns.org"
      ] }),
      toolbar: /* @__PURE__ */ o.jsx(Rc, { s: u }),
      className: "zq-win zq-win--compact",
      body: { className: "zq-body zq-body--compact" },
      children: /* @__PURE__ */ o.jsxs("div", { className: "zq-c-main", children: [
        /* @__PURE__ */ o.jsxs("header", { className: "zq-c-head", children: [
          /* @__PURE__ */ o.jsxs("div", { children: [
            /* @__PURE__ */ o.jsx("div", { className: "zq-eyebrow", children: "Workspace" }),
            /* @__PURE__ */ o.jsx("h1", { className: "zq-title", children: "Results" })
          ] }),
          /* @__PURE__ */ o.jsx(Ai, { tone: u.completed ? "success" : "accent", dot: !0, children: u.completed ? "DONE" : "RUN" })
        ] }),
        /* @__PURE__ */ o.jsxs("div", { className: "zq-c-summary", children: [
          /* @__PURE__ */ o.jsx("span", { className: "zq-c-target", children: "zentriq.duckdns.org/terms" }),
          /* @__PURE__ */ o.jsxs("span", { className: "zq-c-counts", children: [
            /* @__PURE__ */ o.jsx("b", { children: m.pass }),
            " pass ",
            /* @__PURE__ */ o.jsx("b", { "data-fail": !0, children: m.fail }),
            " fail"
          ] })
        ] }),
        /* @__PURE__ */ o.jsx("div", { className: "zq-c-progress", children: /* @__PURE__ */ o.jsx("span", { style: { width: `${u.done / rn.length * 100}%` } }) }),
        /* @__PURE__ */ o.jsx("div", { className: "zq-c-list", children: Array.from({ length: 4 }, (S, j) => {
          const F = Co(u)[j];
          return F ? /* @__PURE__ */ o.jsxs(
            "div",
            {
              className: "zq-c-row",
              "data-target": F.id === "TC-002" ? "case-tc002" : void 0,
              "data-selected": u.selected === F.id || void 0,
              children: [
                /* @__PURE__ */ o.jsx("span", { className: "zq-c-id", children: F.id }),
                /* @__PURE__ */ o.jsx("span", { className: "zq-c-title", children: F.title }),
                /* @__PURE__ */ o.jsx(Eo, { status: zc(u, j) })
              ]
            },
            F.id
          ) : /* @__PURE__ */ o.jsxs("div", { className: "zq-c-row zq-c-row--filler", children: [
            /* @__PURE__ */ o.jsx(Bn, { w: 32, h: 6, tone: j < 2 ? 2 : 1 }),
            /* @__PURE__ */ o.jsx(Bn, { w: j % 2 ? 146 : 176, h: 6, tone: j < 2 ? 2 : 1 }),
            /* @__PURE__ */ o.jsx(Bn, { w: 48, h: 14, r: 7, tone: 1 })
          ] }, `f-${j}`);
        }) }),
        /* @__PURE__ */ o.jsxs("div", { className: "zq-c-sheet", "data-open": a ? "true" : "false", children: [
          /* @__PURE__ */ o.jsxs("div", { className: "zq-c-sheet-head", children: [
            /* @__PURE__ */ o.jsxs("span", { className: "zq-c-insp-id", children: [
              x.id,
              " · ",
              x.pri,
              " · ",
              x.cat
            ] }),
            /* @__PURE__ */ o.jsx(Eo, { status: x.status })
          ] }),
          /* @__PURE__ */ o.jsx("div", { className: "zq-c-insp-title", children: x.title }),
          /* @__PURE__ */ o.jsx("div", { className: "zq-c-insp-actual", children: x.actual })
        ] }),
        /* @__PURE__ */ o.jsx("span", { className: "zq-rest", "data-target": "rest" })
      ] })
    }
  );
}
function M0() {
  const u = [
    ["Overview", Ff, !1],
    ["Results", If, !0],
    ["Pull requests", Of, !1],
    ["Configs", $f, !1],
    ["Memory", Lf, !1]
  ];
  return /* @__PURE__ */ o.jsxs("div", { className: "zq-side", children: [
    /* @__PURE__ */ o.jsxs("div", { className: "zq-brand", children: [
      /* @__PURE__ */ o.jsx("span", { className: "zq-logo", children: "Z" }),
      /* @__PURE__ */ o.jsx("span", { className: "zq-wordmark", children: "zentriq" })
    ] }),
    /* @__PURE__ */ o.jsxs("div", { className: "zq-ws", children: [
      /* @__PURE__ */ o.jsx("span", { className: "zq-ws-label", children: "WORKSPACE" }),
      /* @__PURE__ */ o.jsx("span", { className: "zq-ws-name", children: "Zentriq Demo" }),
      /* @__PURE__ */ o.jsx("span", { className: "zq-ws-plan", children: "PRO · 14/30 AUDITS" })
    ] }),
    /* @__PURE__ */ o.jsx("nav", { className: "zq-nav", children: u.map(([m, a, x]) => /* @__PURE__ */ o.jsxs("span", { className: "zq-nav-item", "data-active": x || void 0, children: [
      /* @__PURE__ */ o.jsx(a, { size: 13, strokeWidth: 1.7 }),
      m
    ] }, m)) }),
    /* @__PURE__ */ o.jsxs("div", { className: "zq-pipeline", children: [
      /* @__PURE__ */ o.jsx("span", { className: "zq-label", children: "PIPELINE" }),
      /* @__PURE__ */ o.jsx("p", { children: "crawl → recall → plan → execute → heal → report" })
    ] }),
    /* @__PURE__ */ o.jsxs("div", { className: "zq-side-foot", children: [
      /* @__PURE__ */ o.jsxs("div", { className: "zq-usage-row", children: [
        /* @__PURE__ */ o.jsx("span", { children: "USAGE" }),
        /* @__PURE__ */ o.jsx("span", { children: "14/30" })
      ] }),
      /* @__PURE__ */ o.jsx("div", { className: "zq-usage-bar", children: /* @__PURE__ */ o.jsx("span", {}) })
    ] })
  ] });
}
function A0({ s: u, compact: m }) {
  return /* @__PURE__ */ o.jsxs("div", { className: "zq-phases", "data-compact": m || void 0, children: [
    _0.map((a, x) => /* @__PURE__ */ o.jsxs("span", { className: "zq-phase", "data-state": L0(u, x), children: [
      /* @__PURE__ */ o.jsx("i", {}),
      a
    ] }, a)),
    /* @__PURE__ */ o.jsx("span", { className: "zq-phase-spacer" }),
    /* @__PURE__ */ o.jsxs("span", { className: "zq-progress", children: [
      u.done,
      "/",
      rn.length
    ] })
  ] });
}
function Lr({ label: u, value: m, tone: a }) {
  return /* @__PURE__ */ o.jsxs("div", { className: "zq-stat", "data-tone": a, "data-k": u, children: [
    /* @__PURE__ */ o.jsx("span", { className: "zq-label", children: u }),
    /* @__PURE__ */ o.jsx("b", { children: m })
  ] });
}
function Eo({ status: u }) {
  const m = u === "PASS" ? "success" : u === "FAIL" ? "danger" : u === "RUNNING" ? "warning" : "neutral";
  return /* @__PURE__ */ o.jsx(Ai, { tone: m, dot: !0, className: "zq-status", children: u === "RUNNING" ? "RUN" : u });
}
function O0({ s: u }) {
  const m = Co(u);
  return /* @__PURE__ */ o.jsxs("div", { className: "zq-matrix", children: [
    /* @__PURE__ */ o.jsxs("div", { className: "zq-matrix-head", children: [
      /* @__PURE__ */ o.jsx("span", { className: "zq-matrix-title", children: "Test matrix" }),
      /* @__PURE__ */ o.jsx("span", { className: "zq-run-chip", children: "3c44dd08" }),
      /* @__PURE__ */ o.jsxs("span", { className: "zq-filters", children: [
        /* @__PURE__ */ o.jsx("span", { "data-on": !0, children: "All" }),
        /* @__PURE__ */ o.jsx("span", { children: "Pass" }),
        /* @__PURE__ */ o.jsx("span", { children: "Fail" }),
        /* @__PURE__ */ o.jsx("span", { children: "Blocked" })
      ] }),
      /* @__PURE__ */ o.jsx("span", { className: "zq-filter", children: "filter…" })
    ] }),
    /* @__PURE__ */ o.jsxs("div", { className: "zq-table", children: [
      /* @__PURE__ */ o.jsxs("div", { className: "zq-tr zq-th", children: [
        /* @__PURE__ */ o.jsx("span", { children: "ID" }),
        /* @__PURE__ */ o.jsx("span", { children: "PRI" }),
        /* @__PURE__ */ o.jsx("span", { children: "CATEGORY" }),
        /* @__PURE__ */ o.jsx("span", { children: "TEST CASE" }),
        /* @__PURE__ */ o.jsx("span", { children: "STATUS" })
      ] }),
      Array.from({ length: 8 }, (a, x) => {
        const S = m[x];
        return S ? /* @__PURE__ */ o.jsxs(
          "div",
          {
            className: "zq-tr",
            "data-target": S.id === "TC-002" ? "case-tc002" : void 0,
            "data-selected": u.selected === S.id || void 0,
            children: [
              /* @__PURE__ */ o.jsx("span", { className: "zq-td-id", children: S.id }),
              /* @__PURE__ */ o.jsx("span", { className: "zq-td-pri", "data-pri": S.pri, children: S.pri }),
              /* @__PURE__ */ o.jsx("span", { className: "zq-td-cat", children: S.cat }),
              /* @__PURE__ */ o.jsx("span", { className: "zq-td-title", children: S.title }),
              /* @__PURE__ */ o.jsx("span", { children: /* @__PURE__ */ o.jsx(Eo, { status: zc(u, x) }) })
            ]
          },
          S.id
        ) : /* @__PURE__ */ o.jsxs("div", { className: "zq-tr zq-tr--filler", children: [
          /* @__PURE__ */ o.jsx(Bn, { w: 34, h: 6, tone: x < 5 ? 2 : 1 }),
          /* @__PURE__ */ o.jsx(Bn, { w: 22, h: 6, tone: x < 5 ? 2 : 1 }),
          /* @__PURE__ */ o.jsx(Bn, { w: 62, h: 6, tone: x < 5 ? 2 : 1 }),
          /* @__PURE__ */ o.jsx(Bn, { w: x % 2 ? 150 : 184, h: 6, tone: x < 5 ? 2 : 1 }),
          /* @__PURE__ */ o.jsx(Bn, { w: 48, h: 14, r: 7, tone: 1 })
        ] }, `f-${x}`);
      })
    ] })
  ] });
}
function F0({ s: u, selected: m }) {
  const a = m || rn[1];
  return /* @__PURE__ */ o.jsxs("div", { className: "zq-inspector", children: [
    /* @__PURE__ */ o.jsxs("div", { className: "zq-insp-head", children: [
      /* @__PURE__ */ o.jsx(Bf, { items: ["Inspector", "Live log"], value: u.tab, targets: ["tab-inspector", "tab-log"] }),
      m && /* @__PURE__ */ o.jsx(Ai, { tone: m.status === "FAIL" ? "danger" : "success", dot: !0, children: m.status })
    ] }),
    u.tab === 0 ? /* @__PURE__ */ o.jsxs(o.Fragment, { children: [
      /* @__PURE__ */ o.jsxs("div", { className: "zq-insp-body", "data-active": m ? "true" : "false", children: [
        /* @__PURE__ */ o.jsxs("div", { className: "zq-insp-case", children: [
          /* @__PURE__ */ o.jsxs("span", { className: "zq-insp-id", children: [
            a.id,
            " · guest"
          ] }),
          /* @__PURE__ */ o.jsx("span", { className: "zq-insp-title", children: a.title })
        ] }),
        /* @__PURE__ */ o.jsxs("div", { className: "zq-chips", children: [
          /* @__PURE__ */ o.jsx("span", { children: a.pri }),
          /* @__PURE__ */ o.jsx("span", { children: a.cat }),
          /* @__PURE__ */ o.jsx("span", { children: "Accessibility" })
        ] }),
        /* @__PURE__ */ o.jsxs("div", { className: "zq-field-row", children: [
          /* @__PURE__ */ o.jsx(Pi, { label: "ACTION", value: "accessibility_check", mono: !0 }),
          /* @__PURE__ */ o.jsx(Pi, { label: "LOCATOR", value: "none: —", mono: !0 })
        ] }),
        /* @__PURE__ */ o.jsx(Pi, { label: "EXPECTED", value: "All inputs have accessible names and the page exposes an H1.", wrap: !0 }),
        /* @__PURE__ */ o.jsx(Pi, { label: "ACTUAL", value: "AssertionError: Accessibility findings: no H1 element | healer: no grounded alternative locator found", wrap: !0, danger: !0 }),
        /* @__PURE__ */ o.jsxs("div", { className: "zq-steps", children: [
          /* @__PURE__ */ o.jsx("span", { className: "zq-label", children: "STEPS" }),
          /* @__PURE__ */ o.jsx("span", { children: "1 Check accessible names · 2 Assert H1" })
        ] }),
        /* @__PURE__ */ o.jsxs("div", { className: "zq-shot", children: [
          /* @__PURE__ */ o.jsxs("div", { className: "zq-shot-bar", children: [
            /* @__PURE__ */ o.jsx("i", {}),
            /* @__PURE__ */ o.jsx("i", {}),
            /* @__PURE__ */ o.jsx("i", {}),
            /* @__PURE__ */ o.jsx("em", { children: "saucedemo.com" })
          ] }),
          /* @__PURE__ */ o.jsxs("div", { className: "zq-shot-page", children: [
            /* @__PURE__ */ o.jsx("div", { className: "zq-shot-mark", children: "Swag Labs" }),
            /* @__PURE__ */ o.jsx("div", { className: "zq-shot-field", children: "Username" }),
            /* @__PURE__ */ o.jsx("div", { className: "zq-shot-field", children: "Password" }),
            /* @__PURE__ */ o.jsx("div", { className: "zq-shot-btn", children: "Login" }),
            /* @__PURE__ */ o.jsx("div", { className: "zq-shot-note", children: "no <h1> found" })
          ] })
        ] }),
        /* @__PURE__ */ o.jsx(Wf, { open: u.artifacts, reveal: "drop", children: /* @__PURE__ */ o.jsxs("div", { className: "zq-artifacts", children: [
          /* @__PURE__ */ o.jsx(Ti, { variant: "secondary", size: "small", icon: /* @__PURE__ */ o.jsx(Mf, { size: 11 }), children: "Excel" }),
          /* @__PURE__ */ o.jsx(Ti, { variant: "secondary", size: "small", icon: /* @__PURE__ */ o.jsx(Tf, { size: 11 }), children: "Bundle" }),
          /* @__PURE__ */ o.jsx(Ti, { variant: "secondary", size: "small", icon: /* @__PURE__ */ o.jsx(Af, { size: 11 }), children: "Plan" })
        ] }) })
      ] }),
      !m && /* @__PURE__ */ o.jsxs("div", { className: "zq-insp-empty", children: [
        /* @__PURE__ */ o.jsx(Pf, { size: 16 }),
        /* @__PURE__ */ o.jsx("span", { children: u.running ? "Executing the matrix…" : "Select a case to inspect." })
      ] })
    ] }) : /* @__PURE__ */ o.jsxs("div", { className: "zq-log", children: [
      /* @__PURE__ */ o.jsxs("div", { children: [
        /* @__PURE__ */ o.jsx("span", { children: "[crawl]" }),
        " 38 elements · 0 console errors"
      ] }),
      /* @__PURE__ */ o.jsxs("div", { children: [
        /* @__PURE__ */ o.jsx("span", { children: "[recall]" }),
        " 12 memories · 3 relevant"
      ] }),
      /* @__PURE__ */ o.jsxs("div", { children: [
        /* @__PURE__ */ o.jsx("span", { children: "[plan]" }),
        " 4 cases · P0–P3"
      ] }),
      /* @__PURE__ */ o.jsxs("div", { children: [
        /* @__PURE__ */ o.jsx("span", { children: "[execute]" }),
        " TC-001 ",
        /* @__PURE__ */ o.jsx("b", { "data-ok": !0, children: "PASS" })
      ] }),
      /* @__PURE__ */ o.jsxs("div", { children: [
        /* @__PURE__ */ o.jsx("span", { children: "[execute]" }),
        " TC-002 ",
        /* @__PURE__ */ o.jsx("b", { "data-bad": !0, children: "FAIL" })
      ] }),
      /* @__PURE__ */ o.jsxs("div", { children: [
        /* @__PURE__ */ o.jsx("span", { children: "[heal]" }),
        " no grounded alternative locator"
      ] }),
      /* @__PURE__ */ o.jsxs("div", { children: [
        /* @__PURE__ */ o.jsx("span", { children: "[report]" }),
        " workbook + suite + gate"
      ] }),
      /* @__PURE__ */ o.jsx("div", { className: "zq-log-caret", children: "█" })
    ] })
  ] });
}
function Pi({ label: u, value: m, mono: a, wrap: x, danger: S }) {
  return /* @__PURE__ */ o.jsxs("div", { className: "zq-field", children: [
    /* @__PURE__ */ o.jsx("div", { className: "zq-label", children: u }),
    /* @__PURE__ */ o.jsx("div", { className: "zq-field-value", "data-mono": a || void 0, "data-wrap": x || void 0, "data-danger": S || void 0, children: m })
  ] });
}
const vc = document.getElementById("zq-console-showcase");
vc && Nf.createRoot(vc).render(
  /* @__PURE__ */ o.jsx(L.StrictMode, { children: /* @__PURE__ */ o.jsx(R0, {}) })
);
